# blog/templatetags/custom_filters.py（项目根目录的templatetags，需新建）
from django import template

register = template.Library()

# 实现 dictitem 过滤器：根据key获取字典/列表的项
@register.filter
def dictitem(obj, key):
    """
    用法：{{ my_dict|dictitem:key }} 或 {{ my_list|dictitem:index }}
    """
    try:
        return obj[key]
    except (KeyError, IndexError, TypeError):
        return ''

# 实现 attr 过滤器：获取对象的属性
@register.filter
def attr(obj, attr_name):
    """
    用法：{{ my_obj|attr:"name" }}
    """
    try:
        return getattr(obj, attr_name)
    except AttributeError:
        return ''