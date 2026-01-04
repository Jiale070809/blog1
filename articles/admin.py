from django.contrib import admin
from articles.models import Article, Category, Tag

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'created_at')
    list_filter = ('user',)
    search_fields = ('name',)

@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'created_at')
    list_filter = ('user',)
    search_fields = ('name',)

@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'category', 'is_published', 'view_count', 'created_at')
    list_filter = ('is_published', 'is_draft', 'category', 'user')
    search_fields = ('title', 'content')
    readonly_fields = ('view_count', 'like_count')
    filter_horizontal = ('tags',)