from django.contrib.auth import get_user_model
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
from comments.models import Comment, Notification  # 优化导入
from django.db.models import Q

User = get_user_model()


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

    def get_context_data(self, **kwargs):
        """补充分类/标签上下文，适配搜索模板"""
        context = super().get_context_data(**kwargs)
        if self.request.user.is_authenticated:
            context['categories'] = Category.objects.filter(user=self.request.user)
            context['tags'] = Tag.objects.filter(user=self.request.user)
        context['search_mode'] = False
        return context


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
        """核心：预处理所有评论（顶级+子评论），模板零查询"""
        context = super().get_context_data(**kwargs)
        article = self.get_object()

        # 1. 统计所有审核通过的评论数
        context['comment_count'] = Comment.objects.filter(
            article=article,
            is_audited=True
        ).count()

        # 2. 查询顶级评论（无父评论+审核通过），按时间倒序
        top_comments = Comment.objects.filter(
            article=article,
            parent=None,
            is_audited=True
        ).order_by('-created_at')

        # 3. 批量查询子评论（避免N+1查询），按时间正序
        top_comment_ids = [c.id for c in top_comments]
        child_comments = Comment.objects.filter(
            article=article,
            parent_id__in=top_comment_ids,
            is_audited=True
        ).order_by('created_at')

        # 4. 构建{父评论ID: 子评论列表}的字典
        child_comment_map = {}
        for child in child_comments:
            if child.parent_id not in child_comment_map:
                child_comment_map[child.parent_id] = []
            child_comment_map[child.parent_id].append(child)

        # 5. 封装最终传递给模板的评论数据
        context['comments_with_children'] = []
        for top_comment in top_comments:
            context['comments_with_children'].append({
                'parent': top_comment,
                'children': child_comment_map.get(top_comment.id, [])  # 无子女则返回空列表
            })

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
        # 修复：统一使用user字段（与模型一致）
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
        return self.get_object().user == self.request.user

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
        return self.get_object().user == self.request.user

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
    articles = Article.objects.filter(user=request.user, is_draft=True).order_by('-created_at')
    context = {
        'articles': articles,
        'is_draft': True,
        'categories': Category.objects.filter(user=request.user),
        'tags': Tag.objects.filter(user=request.user)
    }
    return render(request, 'articles/article_list.html', context)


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
        # 修复：将关联文章的分类置空（统一用user字段）
        Article.objects.filter(category=category, user=request.user).update(category=None)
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
        # 修复：解除标签与文章的关联（统一用user字段）
        articles = Article.objects.filter(tags=tag, user=request.user)
        for article in articles:
            article.tags.remove(tag)
        tag.delete()
        messages.success(request, '标签删除成功！')
        return redirect('articles:tag_list')
    return render(request, 'articles/tag_confirm_delete.html', {'tag': tag})


# 分类筛选
@login_required
def category_filter_view(request, pk):
    """按分类筛选文章"""
    category = get_object_or_404(Category, id=pk, user=request.user)
    articles = Article.objects.filter(
        user=request.user,
        category=category,
        is_published=True,
        is_draft=False
    ).order_by('-created_at')

    # 增加分页（适配列表模板）
    from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
    paginator = Paginator(articles, 10)
    page = request.GET.get('page')
    try:
        articles = paginator.page(page)
    except PageNotAnInteger:
        articles = paginator.page(1)
    except EmptyPage:
        articles = paginator.page(paginator.num_pages)

    context = {
        'articles': articles,
        'current_category': category,
        'categories': Category.objects.filter(user=request.user),
        'tags': Tag.objects.filter(user=request.user),
        'search_mode': False
    }
    return render(request, 'articles/article_list.html', context)


# 标签筛选
@login_required
def tag_filter_view(request, pk):
    """按标签筛选文章"""
    tag = get_object_or_404(Tag, id=pk, user=request.user)
    articles = Article.objects.filter(
        user=request.user,
        tags=tag,
        is_published=True,
        is_draft=False
    ).order_by('-created_at')

    # 增加分页（适配列表模板）
    from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
    paginator = Paginator(articles, 10)
    page = request.GET.get('page')
    try:
        articles = paginator.page(page)
    except PageNotAnInteger:
        articles = paginator.page(1)
    except EmptyPage:
        articles = paginator.page(paginator.num_pages)

    context = {
        'articles': articles,
        'current_tag': tag,
        'categories': Category.objects.filter(user=request.user),
        'tags': Tag.objects.filter(user=request.user),
        'search_mode': False
    }
    return render(request, 'articles/article_list.html', context)


# 文章点赞
@login_required
def article_like_view(request, pk):
    if request.method == 'POST':
        article = get_object_or_404(Article, pk=pk, user=request.user)
        article.increase_like_count()
        # 发送通知
        Notification.objects.create(
            user=article.user,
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
        # 上传到本地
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


# 个人博客文章列表
class UserArticleListView(ListView):
    """个人博客：显示单个用户的所有文章（含未发布）"""
    model = Article
    template_name = 'articles/user_blog.html'  # 个人博客模板
    context_object_name = 'articles'
    paginate_by = 10

    def get_queryset(self):
        """修复：支持按用户名/邮箱查询，容错处理"""
        # 获取URL中的参数（可能是用户名/邮箱）
        user_identifier = self.kwargs['username']
        try:
            # 优先按username查询，无则按email查询
            if '@' in user_identifier:
                user = get_object_or_404(User, email=user_identifier)
            else:
                user = get_object_or_404(User, username=user_identifier)
        except:
            # 无匹配用户时返回空列表
            return Article.objects.none()
        # 查询该用户的所有文章（user字段）
        return Article.objects.filter(user=user).order_by('-created_at')

    def get_context_data(self, **kwargs):
        """补充上下文：当前博客用户"""
        context = super().get_context_data(**kwargs)
        user_identifier = self.kwargs['username']
        try:
            if '@' in user_identifier:
                blog_user = get_object_or_404(User, email=user_identifier)
            else:
                blog_user = get_object_or_404(User, username=user_identifier)
            context['blog_user'] = blog_user
        except:
            context['blog_user'] = None
        return context


# ========== 核心修复：将搜索视图移出类，作为独立函数 ==========
@login_required
def article_search_view(request):
    """
    文章搜索：支持按标题/内容/分类名/标签名搜索
    """
    # 获取搜索参数
    keyword = request.GET.get('keyword', '').strip()
    category_id = request.GET.get('category', '')
    tag_id = request.GET.get('tag', '')

    # 初始化查询集（仅当前用户的已发布文章）
    articles = Article.objects.filter(
        user=request.user,
        is_published=True,
        is_draft=False
    )

    # 1. 关键词搜索（标题/内容/分类/标签）
    if keyword:
        articles = articles.filter(
            Q(title__icontains=keyword) |
            Q(content__icontains=keyword) |
            Q(category__name__icontains=keyword) |
            Q(tags__name__icontains=keyword)
        ).distinct()  # 去重

    # 2. 分类筛选
    if category_id and category_id.isdigit():
        articles = articles.filter(category_id=category_id)

    # 3. 标签筛选
    if tag_id and tag_id.isdigit():
        articles = articles.filter(tags__id=tag_id)

    # 增加排序和分页
    articles = articles.order_by('-created_at')
    from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
    paginator = Paginator(articles, 10)
    page = request.GET.get('page')
    try:
        articles = paginator.page(page)
    except PageNotAnInteger:
        articles = paginator.page(1)
    except EmptyPage:
        articles = paginator.page(paginator.num_pages)

    # 获取当前用户的分类和标签（用于模板下拉框）
    categories = Category.objects.filter(user=request.user)
    tags = Tag.objects.filter(user=request.user)

    context = {
        'articles': articles,
        'keyword': keyword,
        'current_category': category_id,
        'current_tag': tag_id,
        'categories': categories,
        'tags': tags,
        'search_mode': True  # 标记为搜索模式
    }
    return render(request, 'articles/article_list.html', context)