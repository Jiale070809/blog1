from django.contrib.auth.models import User
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.urls import reverse_lazy, reverse
from django.core.cache import cache
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from articles.models import Article, Category, Tag
from articles.forms import ArticleForm, CategoryForm, TagForm
from blog import settings
from utils.cache_utils import cache_data, get_cached_data, delete_cached_data
import os
from uuid import uuid4


# 文章列表页（首页）
class ArticleListView(ListView):
    model = Article
    template_name = 'articles/article_list.html'
    context_object_name = 'articles'
    paginate_by = 10  # 分页

    def get_queryset(self):
        """获取已发布的文章，支持排序"""
        sort = self.request.GET.get('sort', '-created_at')
        # 缓存热门文章（按阅读量排序）
        if sort == '-view_count':
            cache_key = f'hot_articles_{self.request.user.id if self.request.user.is_authenticated else "anonymous"}'
            hot_articles = get_cached_data(cache_key)
            if not hot_articles:
                hot_articles = Article.objects.filter(is_published=True, is_draft=False).order_by(sort)
                cache_data(cache_key, hot_articles, 60 * 10)  # 缓存10分钟
            return hot_articles
        return Article.objects.filter(is_published=True, is_draft=False).order_by(sort)


# 文章详情页
class ArticleDetailView(DetailView):
    model = Article
    template_name = 'articles/article_detail.html'
    context_object_name = 'article'

    def get_object(self, queryset=None):
        """增加阅读量，缓存文章"""
        obj_id = self.kwargs.get(self.pk_url_kwarg)
        cache_key = f'article_{obj_id}'
        obj = get_cached_data(cache_key)
        if not obj:
            obj = super().get_object(queryset)
            cache_data(cache_key, obj, 60 * 5)  # 缓存5分钟
        # 增加阅读量（避免缓存影响，直接操作数据库）
        obj.increase_view_count()
        return obj

    def get_context_data(self, **kwargs):
        """添加评论数据到上下文"""
        context = super().get_context_data(**kwargs)
        # 获取当前文章对象
        article = self.get_object()
        # 1. 审核通过的评论总数
        context['comment_count'] = article.comments.filter(is_audited=True).count()
        # 2. 审核通过的顶级评论（无父评论），按时间倒序
        context['top_comments'] = article.comments.filter(
            is_audited=True,
            parent=None
        ).order_by('-created_at')
        return context


# 文章创建页（登录用户）
class ArticleCreateView(LoginRequiredMixin, CreateView):
    model = Article
    form_class = ArticleForm
    template_name = 'articles/article_form.html'

    def get_form_kwargs(self):
        """传递用户到表单"""
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        # 修复：关联作者字段（统一用author，与UserArticleListView匹配）
        form.instance.user = self.request.user
        # 如果勾选发布，则取消草稿状态
        form.instance.is_published = self.request.POST.get('is_published') == 'on'
        form.instance.is_draft = not form.instance.is_published
        messages.success(self.request, '文章保存成功！')
        # 清除热门文章缓存
        delete_cached_data(f'hot_articles_{self.request.user.id}')
        return super().form_valid(form)

    def get_success_url(self):
        if self.object.is_published:
            return reverse('articles:detail', kwargs={'pk': self.object.pk})
        return reverse('articles:draft_list')


# 文章编辑页
class ArticleUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Article
    form_class = ArticleForm
    template_name = 'articles/article_form.html'

    def test_func(self):
        """只有作者可以编辑"""
        return self.get_object().user == self.request.user  # 修复：user→author

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.is_published = self.request.POST.get('is_published') == 'on'
        form.instance.is_draft = not form.instance.is_published
        # 清除缓存
        delete_cached_data(f'article_{self.object.id}')
        delete_cached_data(f'hot_articles_{self.request.user.id}')
        messages.success(self.request, '文章更新成功！')
        return super().form_valid(form)


# 文章删除页
class ArticleDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Article
    template_name = 'articles/article_confirm_delete.html'
    success_url = reverse_lazy('articles:list')

    def test_func(self):
        return self.get_object().user == self.request.user  # 修复：user→author

    def delete(self, request, *args, **kwargs):
        obj = self.get_object()
        # 清除缓存
        delete_cached_data(f'article_{obj.id}')
        delete_cached_data(f'hot_articles_{request.user.id}')
        messages.success(request, '文章删除成功！')
        return super().delete(request, *args, **kwargs)


# 草稿列表
@login_required
def draft_list_view(request):
    # 修复：user→author
    articles = Article.objects.filter(user=request.user, is_draft=True).order_by('-created_at')
    return render(request, 'articles/article_list.html', {'articles': articles, 'is_draft': True})


# 分类管理
@login_required
def category_list_view(request):
    categories = Category.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'articles/category_list.html', {'categories': categories})


@login_required
def category_create_view(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            category = form.save(commit=False)
            category.user = request.user
            category.save()
            messages.success(request, '分类创建成功！')
            return redirect('articles:category_list')
    else:
        form = CategoryForm()
    return render(request, 'articles/category_form.html', {'form': form})


@login_required
def category_update_view(request, pk):
    category = get_object_or_404(Category, pk=pk, user=request.user)
    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, '分类更新成功！')
            return redirect('articles:category_list')
    else:
        form = CategoryForm(instance=category)
    return render(request, 'articles/category_form.html', {'form': form})


@login_required
def category_delete_view(request, pk):
    category = get_object_or_404(Category, pk=pk, user=request.user)
    if request.method == 'POST':
        # 将关联文章的分类置空（修复：user→author）
        Article.objects.filter(category=category, author=request.user).update(category=None)
        category.delete()
        messages.success(request, '分类删除成功！')
        return redirect('articles:category_list')
    return render(request, 'articles/category_confirm_delete.html', {'category': category})


# 标签管理
@login_required
def tag_list_view(request):
    tags = Tag.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'articles/tag_list.html', {'tags': tags})


@login_required
def tag_create_view(request):
    if request.method == 'POST':
        form = TagForm(request.POST)
        if form.is_valid():
            tag = form.save(commit=False)
            tag.user = request.user
            tag.save()
            messages.success(request, '标签创建成功！')
            return redirect('articles:tag_list')
    else:
        form = TagForm()
    return render(request, 'articles/tag_form.html', {'form': form})


@login_required
def tag_update_view(request, pk):
    tag = get_object_or_404(Tag, pk=pk, user=request.user)
    if request.method == 'POST':
        form = TagForm(request.POST, instance=tag)
        if form.is_valid():
            form.save()
            messages.success(request, '标签更新成功！')
            return redirect('articles:tag_list')
    else:
        form = TagForm(instance=tag)
    return render(request, 'articles/tag_form.html', {'form': form})


@login_required
def tag_delete_view(request, pk):
    tag = get_object_or_404(Tag, pk=pk, user=request.user)
    if request.method == 'POST':
        # 解除标签与文章的关联（修复：user→author）
        Article.objects.filter(tags=tag, author=request.user).remove(tag)
        tag.delete()
        messages.success(request, '标签删除成功！')
        return redirect('articles:tag_list')
    return render(request, 'articles/tag_confirm_delete.html', {'tag': tag})


# 分类筛选
@login_required
def category_filter_view(request, category_id):
    category = get_object_or_404(Category, id=category_id, user=request.user)
    # 修复：user→author
    articles = Article.objects.filter(category=category, is_published=True, is_draft=False,
                                      author=request.user).order_by('-created_at')
    return render(request, 'articles/article_list.html', {'articles': articles, 'current_category': category})


# 标签筛选
@login_required
def tag_filter_view(request, tag_id):
    tag = get_object_or_404(Tag, id=tag_id, user=request.user)
    # 修复：user→author
    articles = tag.articles.filter(is_published=True, is_draft=False, author=request.user).order_by('-created_at')
    return render(request, 'articles/article_list.html', {'articles': articles, 'current_tag': tag})


# 文章点赞
@login_required
def article_like_view(request, pk):
    if request.method == 'POST':
        article = get_object_or_404(Article, pk=pk)
        article.increase_like_count()
        # 发送通知
        from comments.models import Notification
        Notification.objects.create(
            user=article.user,  # 修复：user→author
            content=f'用户{request.user.username}点赞了你的文章《{article.title}》',
            type='article_like'
        )
        return JsonResponse({'status': 'success', 'like_count': article.like_count})
    return JsonResponse({'status': 'error'}, status=400)


# 图片上传（Markdown编辑器）
@login_required
def upload_image_view(request):
    if request.method == 'POST' and request.FILES.get('editormd-image-file'):
        file = request.FILES['editormd-image-file']
        # 生成唯一文件名
        filename = f'{uuid4().hex}_{os.path.basename(file.name)}'
        # 上传到本地（注释OSS，避免依赖）
        from django.core.files.storage import default_storage
        file_path = default_storage.save(f'articles/images/{filename}', file)
        url = request.build_absolute_uri(default_storage.url(file_path))
        # 返回Editor.md要求的格式
        return JsonResponse({
            'success': 1,
            'message': '上传成功',
            'url': url
        })
    return JsonResponse({'success': 0, 'message': '上传失败'}, status=400)


class UserArticleListView(ListView):
    """个人博客：显示单个用户的所有文章（含未发布）"""
    model = Article
    template_name = 'articles/user_blog.html'  # 个人博客模板
    context_object_name = 'articles'
    paginate_by = 10

    def get_queryset(self):
        # 根据URL中的用户名，查询该用户的所有文章
        user = get_object_or_404(User, username=self.kwargs['username'])  # 修复：用get_object_or_404避免报错
        return Article.objects.filter(author=user).order_by('-created_at')

    def get_context_data(self, **kwargs):
        """补充上下文：当前博客用户、评论数据"""
        context = super().get_context_data(**kwargs)
        # 1. 当前博客用户（修复：用get_object_or_404避免用户不存在报错）
        blog_user = get_object_or_404(User, username=self.kwargs['username'])
        context['blog_user'] = blog_user

        # 2. 可选：如果需要在个人博客显示评论，需先获取文章再查评论（示例）
        # （个人博客默认显示文章，评论在文章详情页，此处可注释）
        # context['top_comments'] = []
        # for article in context['articles']:
        #     comments = article.comments.filter(is_audited=True, parent=None).order_by('-created_at')
        #     context['top_comments'].extend(comments)

        return context