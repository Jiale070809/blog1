from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from articles.models import Article
from utils.cache_utils import delete_cached_data

@receiver(post_save, sender=Article)
def clear_article_cache(sender, instance,** kwargs):
    """文章保存时清除缓存"""
    delete_cached_data('hot_articles')
    if instance.id:
        delete_cached_data(f'article_{instance.id}')

@receiver(post_delete, sender=Article)
def clear_article_cache_on_delete(sender, instance, **kwargs):
    """文章删除时清除缓存"""
    delete_cached_data('hot_articles')
    if instance.id:
        delete_cached_data(f'article_{instance.id}')