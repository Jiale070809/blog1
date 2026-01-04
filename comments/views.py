from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.urls import reverse
from articles.models import Article
from comments.models import Comment, Notification
from utils.cache_utils import delete_cached_data
from utils.email_utils import send_notification_email


# 评论列表（嵌套在文章详情页）
def comment_list_view(request, article_id):
    article = get_object_or_404(Article, id=article_id)
    comments = article.comments.filter(is_audited=True, parent=None).order_by('-created_at')
    return render(request, 'comments/comment_list.html', {'comments': comments, 'article': article})


# 发布评论
@login_required
@require_POST
def comment_create_view(request, article_id):
    article = get_object_or_404(Article, id=article_id)
    content = request.POST.get('content', '').strip()
    parent_id = request.POST.get('parent_id')
    if not content:
        messages.error(request, '评论内容不能为空！')
        return redirect('articles:detail', pk=article_id)

    # 创建评论
    parent = None
    if parent_id and parent_id.isdigit():
        parent = get_object_or_404(Comment, id=parent_id, article=article)
    comment = Comment.objects.create(
        article=article,
        user=request.user,
        content=content,
        parent=parent,
        is_audited=True  # 管理员可设置为False，需要审核
    )

    # 发送通知（如果是回复）
    if parent:
        # 数据库通知
        Notification.objects.create(
            user=parent.user,
            content=f'用户{request.user.username}回复了你的评论：{content[:50]}',
            type='comment_reply'
        )
        # 邮件通知（可选）
        send_notification_email(
            parent.user.email,
            '【我的博客】评论回复通知',
            f'<p>你好！用户{request.user.username}回复了你的评论：</p><p>{content}</p><p><a href="{request.build_absolute_uri(reverse("articles:detail", args=[article.id]))}#comment-{comment.id}">点击查看</a></p>'
        )

    # 清除文章缓存
    delete_cached_data(f'article_{article.id}')
    messages.success(request, '评论发布成功！')
    return redirect('articles:detail', pk=article_id)


# 评论点赞（AJAX）
@login_required
@require_POST
def comment_like_view(request, comment_id):
    comment = get_object_or_404(Comment, id=comment_id)
    comment.increase_like_count()
    # 发送通知
    Notification.objects.create(
        user=comment.user,
        content=f'用户{request.user.username}点赞了你的评论',
        type='comment_like'
    )
    # 邮件通知（可选）
    send_notification_email(
        comment.user.email,
        '【我的博客】评论点赞通知',
        f'<p>你好！用户{request.user.username}点赞了你的评论：</p><p>{comment.content[:50]}</p><p><a href="{request.build_absolute_uri(reverse("articles:detail", args=[comment.article.id]))}#comment-{comment.id}">点击查看</a></p>'
    )
    return JsonResponse({'status': 'success', 'like_count': comment.like_count})


# 评论删除（作者/管理员）
@login_required
@require_POST
def comment_delete_view(request, comment_id):
    comment = get_object_or_404(Comment, id=comment_id)
    # 权限验证：作者或管理员
    if request.user != comment.user and not request.user.is_admin:
        return JsonResponse({'status': 'error', 'message': '你没有权限删除该评论！'}, status=403)
    article_id = comment.article.id
    # 删除评论及子评论
    comment.delete()
    # 清除文章缓存
    delete_cached_data(f'article_{article_id}')
    return JsonResponse({'status': 'success', 'message': '评论删除成功！'})


# 回复评论（AJAX，绑定到评论表单）
@login_required
def reply_comment_view(request):
    if request.method == 'POST':
        parent_id = request.POST.get('parent_id')
        if parent_id and parent_id.isdigit():
            parent = get_object_or_404(Comment, id=parent_id)
            return JsonResponse({
                'status': 'success',
                'username': parent.user.username
            })
    return JsonResponse({'status': 'error'}, status=400)