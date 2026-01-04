from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.urls import reverse
from django.contrib.auth import get_user_model
from articles.models import Article
from comments.models import Comment, Notification
from utils.cache_utils import delete_cached_data
from utils.email_utils import send_notification_email

User = get_user_model()


# 评论列表（嵌套在文章详情页）- 优化：返回结构化评论数据（父+子）
def comment_list_view(request, article_id):
    article = get_object_or_404(Article, id=article_id)
    # 查询顶级评论（无父评论）
    parent_comments = article.comments.filter(is_audited=True, parent=None).order_by('-created_at')
    # 构建父评论+子评论的结构化数据
    comment_data = []
    for parent in parent_comments:
        # 查询当前父评论的子评论
        child_comments = parent.children.filter(is_audited=True).order_by('created_at')
        comment_data.append({
            'parent': parent,
            'children': child_comments
        })
    return render(request, 'comments/comment_list.html', {
        'comment_data': comment_data,
        'article': article,
        'comment_count': article.comments.filter(is_audited=True).count()
    })


# 发布评论（核心：修复回复逻辑+增强参数验证）
@login_required
@require_POST
def comment_create_view(request, article_id):
    """创建评论/回复，支持AJAX和普通POST请求"""
    try:
        article = get_object_or_404(Article, id=article_id)
        content = request.POST.get('content', '').strip()
        parent_id = request.POST.get('parent_id', '').strip()

        # 1. 基础验证
        if not content:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'status': 'error', 'msg': '评论内容不能为空！'}, status=400)
            messages.error(request, '评论内容不能为空！')
            return redirect(reverse('articles:detail', kwargs={'pk': article_id}))

        # 2. 处理父评论（回复场景）
        parent = None
        if parent_id and parent_id.isdigit():
            parent = get_object_or_404(Comment, id=parent_id, article=article)

        # 3. 创建评论
        comment = Comment.objects.create(
            article=article,
            user=request.user,
            content=content,
            parent=parent,
            is_audited=True  # 生产环境可改为False，需后台审核
        )

        # 4. 发送通知（回复场景）
        if parent:
            # 数据库通知
            Notification.objects.create(
                user=parent.user,
                content=f'用户{request.user.username}回复了你的评论：{content[:50]}',
                type='comment_reply'
            )
            # 邮件通知（增加异常捕获，避免邮件发送失败导致评论创建失败）
            try:
                send_notification_email(
                    parent.user.email,
                    '【我的博客】评论回复通知',
                    f'<p>你好！用户{request.user.username}回复了你的评论：</p>'
                    f'<p>{content}</p>'
                    f'<p><a href="{request.build_absolute_uri(reverse("articles:detail", args=[article.id]))}#comment-{comment.id}">点击查看</a></p>'
                )
            except Exception as e:
                # 记录邮件发送失败日志，不影响评论创建
                print(f"邮件通知失败：{e}")

        # 5. 清除缓存
        delete_cached_data(f'article_{article.id}')

        # 6. 区分AJAX和普通请求返回结果
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'status': 'success',
                'msg': '评论发布成功！',
                'comment': {
                    'id': comment.id,
                    'username': request.user.username,
                    'content': comment.content,
                    'created_at': comment.created_at.strftime('%Y-%m-%d %H:%M'),
                    'parent_id': parent.id if parent else None
                }
            })
        else:
            messages.success(request, '评论发布成功！')
            return redirect(reverse('articles:detail', kwargs={'pk': article_id}) + f'#comment-{comment.id}')

    except Exception as e:
        # 全局异常捕获，避免500错误
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'status': 'error', 'msg': f'评论发布失败：{str(e)}'}, status=500)
        messages.error(request, f'评论发布失败：{str(e)}')
        return redirect(reverse('articles:detail', kwargs={'pk': article_id}))


# 评论点赞（优化：增加权限验证+异常处理）
@login_required
@require_POST
def comment_like_view(request, comment_id):
    try:
        comment = get_object_or_404(Comment, id=comment_id)

        # 防止自己点赞自己的评论（可选）
        if comment.user == request.user:
            return JsonResponse({'status': 'error', 'msg': '不能点赞自己的评论！'}, status=400)

        # 增加点赞数（建议在模型中实现原子操作，避免并发问题）
        comment.increase_like_count()

        # 发送通知
        Notification.objects.create(
            user=comment.user,
            content=f'用户{request.user.username}点赞了你的评论：{comment.content[:20]}',
            type='comment_like'
        )

        # 邮件通知（异常捕获）
        try:
            send_notification_email(
                comment.user.email,
                '【我的博客】评论点赞通知',
                f'<p>你好！用户{request.user.username}点赞了你的评论：</p>'
                f'<p>{comment.content[:50]}</p>'
                f'<p><a href="{request.build_absolute_uri(reverse("articles:detail", args=[comment.article.id]))}#comment-{comment.id}">点击查看</a></p>'
            )
        except Exception as e:
            print(f"点赞邮件通知失败：{e}")

        return JsonResponse({
            'status': 'success',
            'like_count': comment.like_count,
            'msg': '点赞成功！'
        })
    except Exception as e:
        return JsonResponse({'status': 'error', 'msg': f'点赞失败：{str(e)}'}, status=500)


# 评论删除（优化：完善权限控制+批量删除子评论）
@login_required
@require_POST
def comment_delete_view(request, comment_id):
    try:
        comment = get_object_or_404(Comment, id=comment_id)
        article_id = comment.article.id

        # 权限验证：评论作者/文章作者/管理员
        is_article_author = comment.article.user == request.user
        is_comment_author = comment.user == request.user
        is_admin = request.user.is_superuser or getattr(request.user, 'is_admin', False)

        if not (is_comment_author or is_article_author or is_admin):
            return JsonResponse({'status': 'error', 'msg': '你没有权限删除该评论！'}, status=403)

        # 删除当前评论及所有子评论（级联删除，也可根据需求保留子评论）
        comment.delete()  # Comment模型中parent字段on_delete=CASCADE，会自动删除子评论

        # 清除缓存
        delete_cached_data(f'article_{article_id}')

        return JsonResponse({
            'status': 'success',
            'msg': '评论删除成功！',
            'article_id': article_id
        })
    except Exception as e:
        return JsonResponse({'status': 'error', 'msg': f'删除失败：{str(e)}'}, status=500)


# 回复评论（优化：统一返回格式+增强容错）
@login_required
def reply_comment_view(request):
    """处理前端回复按钮的AJAX请求，返回被回复人信息"""
    if request.method != 'POST':
        return HttpResponseBadRequest('仅支持POST请求')

    try:
        parent_id = request.POST.get('parent_id', '').strip()
        if not parent_id or not parent_id.isdigit():
            return JsonResponse({'status': 'error', 'msg': '无效的父评论ID！'}, status=400)

        parent = get_object_or_404(Comment, id=parent_id)
        return JsonResponse({
            'status': 'success',
            'username': parent.user.username,
            'parent_id': parent.id,
            'article_id': parent.article.id
        })
    except Exception as e:
        return JsonResponse({'status': 'error', 'msg': f'获取回复信息失败：{str(e)}'}, status=500)