from django import forms
from articles.models import Article, Category, Tag

class CategoryForm(forms.ModelForm):
    """分类表单"""
    name = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control'}))

    class Meta:
        model = Category
        fields = ('name',)

class TagForm(forms.ModelForm):
    """标签表单"""
    name = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control'}))

    class Meta:
        model = Tag
        fields = ('name',)

class ArticleForm(forms.ModelForm):
    """文章表单"""
    title = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control'}))
    excerpt = forms.CharField(required=False, widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2}))
    content = forms.CharField(widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 20}), label='内容（支持Markdown）')
    category = forms.ModelChoiceField(
        queryset=Category.objects.none(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'}),
        empty_label='选择分类'
    )
    tags = forms.ModelMultipleChoiceField(
        queryset=Tag.objects.none(),
        required=False,
        widget=forms.SelectMultiple(attrs={'class': 'form-control'}),
    )

    class Meta:
        model = Article
        fields = ('title', 'excerpt', 'content', 'category', 'tags', 'is_published')

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user:
            # 只显示当前用户的分类和标签
            self.fields['category'].queryset = Category.objects.filter(user=user)
            self.fields['tags'].queryset = Tag.objects.filter(user=user)