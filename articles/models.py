from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from django.utils.html import strip_tags
import markdown
from utils.seo_utils import generate_meta_description

class Category(models.Model):
    """文章分类（用户级）"""
    name = models.CharField(verbose_name=_('分类名称'), max_length=50)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name=_('所属用户'), related_name='categories')
    created_at = models.DateTimeField(verbose_name=_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(verbose_name=_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('分类')
        verbose_name_plural = _('分类')
        unique_together = ('name', 'user')  # 同一用户分类名称唯一
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'name']),
        ]

    def __str__(self):
        return f'{self.user.username} - {self.name}'

class Tag(models.Model):
    """文章标签（用户级）"""
    name = models.CharField(verbose_name=_('标签名称'), max_length=50)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name=_('所属用户'), related_name='tags')
    created_at = models.DateTimeField(verbose_name=_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(verbose_name=_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('标签')
        verbose_name_plural = _('标签')
        unique_together = ('name', 'user')  # 同一用户标签名称唯一
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'name']),
        ]

    def __str__(self):
        return f'{self.user.username} - {self.name}'

class Article(models.Model):
    """博客文章"""
    title = models.CharField(verbose_name=_('标题'), max_length=200)
    content = models.TextField(verbose_name=_('内容'))
    excerpt = models.CharField(verbose_name=_('摘要'), max_length=500, null=True, blank=True)  # 文章摘要
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name=_('作者'), related_name='articles')
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, verbose_name=_('分类'), null=True, blank=True, related_name='articles')
    tags = models.ManyToManyField(Tag, verbose_name=_('标签'), blank=True, related_name='articles')
    is_published = models.BooleanField(verbose_name=_('是否发布'), default=False)
    is_draft = models.BooleanField(verbose_name=_('是否草稿'), default=True)
    view_count = models.PositiveIntegerField(verbose_name=_('阅读量'), default=0)
    like_count = models.PositiveIntegerField(verbose_name=_('点赞数'), default=0)
    created_at = models.DateTimeField(verbose_name=_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(verbose_name=_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('文章')
        verbose_name_plural = _('文章')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['-view_count']),
            models.Index(fields=['is_published', 'is_draft']),
            models.Index(fields=['user', 'is_published']),
        ]

    def __str__(self):
        return self.title

    def increase_view_count(self):
        """增加阅读量（避免并发问题）"""
        from django.db.models import F
        self.view_count = F('view_count') + 1
        self.save(update_fields=['view_count'])
        self.refresh_from_db(fields=['view_count'])

    def increase_like_count(self):
        """增加点赞数"""
        from django.db.models import F
        self.like_count = F('like_count') + 1
        self.save(update_fields=['like_count'])
        self.refresh_from_db(fields=['like_count'])

    def get_markdown_content(self):
        """将Markdown内容渲染为HTML"""
        return markdown.markdown(
            self.content,
            extensions=[
                'markdown.extensions.extra',
                'markdown.extensions.codehilite',
                'markdown.extensions.toc',
            ]
        )

    def save(self, *args, **kwargs):
        """重写保存方法，自动生成摘要"""
        if not self.excerpt:
            # 提取Markdown内容的纯文本作为摘要
            plain_text = strip_tags(self.get_markdown_content())
            self.excerpt = generate_meta_description(plain_text)
        super().save(*args, **kwargs)