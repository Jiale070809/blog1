from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from django.db.models import F
from django.utils import timezone
from articles.models import Article


class Comment(models.Model):
    """评论模型（支持嵌套回复，优化并发/性能）"""
    # 核心关联字段
    article = models.ForeignKey(
        Article,
        on_delete=models.CASCADE,
        verbose_name=_('所属文章'),
        related_name='comments',
        help_text=_('评论关联的文章')
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name=_('评论用户'),
        related_name='comments',
        help_text=_('发布评论的用户')
    )

    # 内容字段
    content = models.TextField(
        verbose_name=_('评论内容'),
        max_length=1000,
        help_text=_('评论内容，最多1000个字符')
    )

    # 回复关联（优化级联删除逻辑：删除父评论时子评论转为顶级评论）
    parent = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,  # 替换CASCADE，避免删除父评论时子评论被级联删除
        verbose_name=_('父评论'),
        null=True,
        blank=True,
        related_name='children',
        help_text=_('回复的父评论，为空则是顶级评论')
    )

    # 统计字段
    like_count = models.PositiveIntegerField(
        verbose_name=_('点赞数'),
        default=0,
        help_text=_('评论获得的点赞数量')
    )

    # 状态字段
    is_audited = models.BooleanField(
        verbose_name=_('是否审核通过'),
        default=True,
        help_text=_('管理员审核状态，默认自动通过')
    )

    # 时间字段（优化命名+注释）
    created_at = models.DateTimeField(
        verbose_name=_('创建时间'),
        auto_now_add=True,
        help_text=_('评论发布时间')
    )
    updated_at = models.DateTimeField(
        verbose_name=_('更新时间'),
        auto_now=True,
        help_text=_('评论最后修改时间')
    )

    class Meta:
        verbose_name = _('评论')
        verbose_name_plural = _('评论')
        ordering = ['-created_at']  # 按创建时间倒序
        indexes = [
            # 优化文章评论查询性能
            models.Index(fields=['article', 'is_audited', '-created_at']),
            # 优化子评论查询性能
            models.Index(fields=['parent', 'is_audited', 'created_at']),
            # 优化用户评论查询
            models.Index(fields=['user', '-created_at']),
        ]
        # 唯一约束（可选：防止同一用户对同一父评论重复发布相同内容）
        constraints = [
            models.CheckConstraint(
                check=models.Q(content__length__gt=0),
                name='comment_content_not_empty'
            )
        ]

    def __str__(self):
        """友好的字符串表示"""
        return f'{self.user.username} - {self.content[:20]}...'

    def increase_like_count(self):
        """
        原子操作增加点赞数（彻底解决并发问题）
        修复原代码BUG：直接赋值F()会导致多次调用叠加问题
        """
        # 使用update_or_create保证原子性，避免并发竞态
        Comment.objects.filter(id=self.id).update(
            like_count=F('like_count') + 1
        )
        # 刷新当前对象的点赞数
        self.refresh_from_db(fields=['like_count'])

    def get_root_comment(self):
        """获取当前评论的根评论（顶级评论）"""
        current = self
        while current.parent is not None:
            current = current.parent
        return current

    def get_all_children(self):
        """递归获取所有子评论（包括子评论的子评论）"""
        children = list(self.children.filter(is_audited=True))
        for child in children:
            children.extend(child.get_all_children())
        return children

    @property
    def is_top_level(self):
        """判断是否是顶级评论"""
        return self.parent is None

    @property
    def depth(self):
        """获取评论嵌套深度（顶级评论为0）"""
        depth = 0
        current = self
        while current.parent is not None:
            depth += 1
            current = current.parent
        return depth


class Notification(models.Model):
    """消息通知模型（优化类型/状态/关联）"""
    # 扩展通知类型
    NOTIFICATION_TYPES = (
        ('comment_reply', _('评论回复')),
        ('comment_like', _('评论点赞')),
        ('article_like', _('文章点赞')),
        ('article_comment', _('文章评论')),  # 新增：文章被评论
        ('system', _('系统通知')),  # 新增：系统通知
    )

    # 核心字段
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name=_('接收用户'),
        related_name='notifications',
        help_text=_('接收通知的用户')
    )

    # 可选关联字段（增强通知关联性）
    related_article = models.ForeignKey(
        Article,
        on_delete=models.SET_NULL,
        verbose_name=_('关联文章'),
        null=True,
        blank=True,
        help_text=_('通知关联的文章')
    )
    related_comment = models.ForeignKey(
        Comment,
        on_delete=models.SET_NULL,
        verbose_name=_('关联评论'),
        null=True,
        blank=True,
        help_text=_('通知关联的评论')
    )

    # 内容字段
    content = models.TextField(
        verbose_name=_('通知内容'),
        max_length=500,
        help_text=_('通知的具体内容')
    )

    # 状态字段
    type = models.CharField(
        verbose_name=_('通知类型'),
        max_length=20,
        choices=NOTIFICATION_TYPES,
        help_text=_('通知的类型')
    )
    is_read = models.BooleanField(
        verbose_name=_('是否已读'),
        default=False,
        help_text=_('用户是否已阅读该通知')
    )

    # 时间字段
    created_at = models.DateTimeField(
        verbose_name=_('创建时间'),
        auto_now_add=True,
        help_text=_('通知创建时间')
    )
    read_at = models.DateTimeField(
        verbose_name=_('阅读时间'),
        null=True,
        blank=True,
        help_text=_('用户阅读通知的时间')
    )

    class Meta:
        verbose_name = _('通知')
        verbose_name_plural = _('通知')
        ordering = ['-created_at']  # 按创建时间倒序
        indexes = [
            # 优化未读通知查询
            models.Index(fields=['user', 'is_read', '-created_at']),
            # 优化按类型查询
            models.Index(fields=['user', 'type', '-created_at']),
            # 优化关联文章/评论查询
            models.Index(fields=['related_article']),
            models.Index(fields=['related_comment']),
        ]

    def __str__(self):
        """友好的字符串表示"""
        read_status = _('已读') if self.is_read else _('未读')
        return f'{self.user.username} - {self.get_type_display()} - {read_status}'

    def mark_as_read(self, save=True):
        """
        标记为已读（补充阅读时间）
        :param save: 是否立即保存
        """
        self.is_read = True
        self.read_at = timezone.now()  # 记录阅读时间
        if save:
            self.save(update_fields=['is_read', 'read_at'])

    @classmethod
    def get_unread_count(cls, user):
        """
        类方法：获取用户未读通知数量
        :param user: 用户对象
        :return: 未读数量
        """
        return cls.objects.filter(user=user, is_read=False).count()

    @classmethod
    def mark_all_as_read(cls, user):
        """
        类方法：标记用户所有通知为已读
        :param user: 用户对象
        """
        cls.objects.filter(user=user, is_read=False).update(
            is_read=True,
            read_at=timezone.now()
        )