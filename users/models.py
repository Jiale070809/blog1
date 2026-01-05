import random
import string

from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

class User(AbstractUser):
    """自定义用户模型，扩展内置User"""
    nickname = models.CharField('昵称', max_length=50, blank=True)  # 确认该字段存在
    avatar = models.ImageField('头像', upload_to='avatars/', blank=True, null=True)
    bio = models.TextField('个人简介', max_length=500, blank=True,default='')
    is_admin = models.BooleanField(verbose_name=_('是否为管理员'), default=False)
    created_at = models.DateTimeField(verbose_name=_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(verbose_name=_('更新时间'), auto_now=True)
    email = models.EmailField('邮箱', unique=True)

class EmailVerifyCode(models.Model):
    """邮箱验证码模型"""
    email = models.EmailField('邮箱')
    code = models.CharField('验证码', max_length=6)  # 6位数字验证码
    create_time = models.DateTimeField('创建时间', default=timezone.now)
    is_used = models.BooleanField('是否使用', default=False)

    class Meta:
        verbose_name = '邮箱验证码'
        verbose_name_plural = '邮箱验证码'

    @classmethod
    def generate_code(cls):
        """生成6位数字验证码"""
        return ''.join(random.choices(string.digits, k=6))

    def is_expired(self):
        """判断验证码是否过期（5分钟）"""
        from django.conf import settings
        expire_time = timezone.timedelta(seconds=getattr(settings, 'CODE_EXPIRE_TIME', 300))
        return timezone.now() - self.create_time > expire_time

    def __str__(self):
        return self.username

class BlogSetting(models.Model):
    """博客个性化设置"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, verbose_name=_('用户'), related_name='blog_setting')
    blog_title = models.CharField(verbose_name=_('博客标题'), max_length=100, default='我的博客')
    description = models.TextField(verbose_name=_('博客描述'), null=True, blank=True, max_length=500)
    background = models.ImageField(upload_to='blog_background/', verbose_name=_('背景图片'), null=True, blank=True)
    theme = models.CharField(verbose_name=_('主题'), max_length=50, default='default', choices=[
        ('default', _('默认主题')),
        ('dark', _('暗黑主题')),
        ('light', _('浅色主题')),
    ])
    created_at = models.DateTimeField(verbose_name=_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(verbose_name=_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('博客设置')
        verbose_name_plural = _('博客设置')

    def __str__(self):
        return f'{self.user.username}的博客设置'