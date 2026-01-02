from haystack import indexes
from articles.models import Article

class ArticleIndex(indexes.SearchIndex, indexes.Indexable):
    """文章搜索索引"""
    text = indexes.CharField(document=True, use_template=True)  # 全文搜索字段
    title = indexes.CharField(model_attr='title')
    content = indexes.CharField(model_attr='content')
    created_at = indexes.DateTimeField(model_attr='created_at')

    def get_model(self):
        return Article

    def index_queryset(self, using=None):
        """只索引已发布的文章"""
        return self.get_model().objects.filter(is_published=True, is_draft=False)