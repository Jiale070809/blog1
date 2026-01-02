from django.utils.text import slugify

def generate_seo_title(title):
    """生成SEO友好的标题"""
    return slugify(title) + "-我的博客"

def generate_meta_description(content, length=160):
    """生成Meta描述（截取内容前length个字符）"""
    content = content.replace("\n", "").replace(" ", "").strip()
    return content[:length] + "..." if len(content) > length else content