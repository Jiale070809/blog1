from django.core.cache import cache

def cache_data(key, data, timeout=60*10):
    """缓存数据"""
    cache.set(key, data, timeout)

def get_cached_data(key):
    """获取缓存数据"""
    return cache.get(key)

def delete_cached_data(key):
    """删除缓存数据"""
    cache.delete(key)