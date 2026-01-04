from django.contrib import admin
from comments.models import Comment, Notification

@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('content', 'user', 'article', 'parent', 'is_audited', 'created_at')
    list_filter = ('is_audited', 'created_at', 'user')
    search_fields = ('content', 'user__username', 'article__title')
    actions = ['audit_comments']

    def audit_comments(self, request, queryset):
        queryset.update(is_audited=True)
    audit_comments.short_description = '审核通过选中的评论'

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'type', 'is_read', 'created_at')
    list_filter = ('type', 'is_read', 'created_at')
    search_fields = ('user__username', 'content')
    actions = ['mark_as_read']

    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)
    mark_as_read.short_description = '标记为已读'