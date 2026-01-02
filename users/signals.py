from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from users.models import BlogSetting

User = get_user_model()

@receiver(post_save, sender=User)
def create_blog_setting(sender, instance, created,** kwargs):
    """用户创建时自动生成博客设置"""
    if created:
        BlogSetting.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_blog_setting(sender, instance, **kwargs):
    """用户保存时更新博客设置"""
    if hasattr(instance, 'blog_setting'):
        instance.blog_setting.save()
    else:
        BlogSetting.objects.create(user=instance)