from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from articles.models import Article
from django.db.models import F

class Comment(models.Model):
    """评论模型（支持回复）"""
    article = models.ForeignKey(Article, on_delete=models.CASCADE, verbose_name=_('所属文章'), related_name='comments')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name=_('评论用户'), related_name='comments')
    content = models.TextField(verbose_name=_('评论内容'), max_length=1000)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, verbose_name=_('父评论'), null=True, blank=True, related_name='children')  # 回复
    like_count = models.PositiveIntegerField(verbose_name=_('点赞数'), default=0)
    is_audited = models.BooleanField(verbose_name=_('是否审核通过'), default=True)  # 管理员审核
    created_at = models.DateTimeField(verbose_name=_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(verbose_name=_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('评论')
        verbose_name_plural = _('评论')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['article', '-created_at']),
            models.Index(fields=['parent', '-created_at']),
            models.Index(fields=['is_audited']),
        ]

    def __str__(self):
        return f'{self.user.username} - {self.content[:20]}'

    def increase_like_count(self):
        """增加点赞数（避免并发）"""
        self.like_count = F('like_count') + 1
        self.save(update_fields=['like_count'])
        self.refresh_from_db(fields=['like_count'])

class Notification(models.Model):
    """消息通知（评论回复、点赞）"""
    NOTIFICATION_TYPES = (
        ('comment_reply', _('评论回复')),
        ('comment_like', _('评论点赞')),
        ('article_like', _('文章点赞')),
    )
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name=_('接收用户'), related_name='notifications')
    content = models.TextField(verbose_name=_('通知内容'), max_length=500)
    type = models.CharField(verbose_name=_('通知类型'), max_length=20, choices=NOTIFICATION_TYPES)
    is_read = models.BooleanField(verbose_name=_('是否已读'), default=False)
    created_at = models.DateTimeField(verbose_name=_('创建时间'), auto_now_add=True)

    class Meta:
        verbose_name = _('通知')
        verbose_name_plural = _('通知')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['is_read']),
        ]

    def __str__(self):
        return f'{self.user.username} - {self.type}'

    def mark_as_read(self):
        """标记为已读"""
        self.is_read = True
        self.save(update_fields=['is_read'])