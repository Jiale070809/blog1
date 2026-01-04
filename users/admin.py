from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.translation import gettext_lazy as _
from users.models import User, BlogSetting

class CustomUserAdmin(UserAdmin):
    """自定义用户后台管理"""
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        (_('Personal info'), {'fields': ('email', 'avatar', 'bio')}),
        (_('Permissions'), {'fields': ('is_active', 'is_staff', 'is_superuser', 'is_admin', 'groups', 'user_permissions')}),
        (_('Important dates'), {'fields': ('last_login', 'date_joined')}),
    )
    list_display = ('username', 'email', 'is_admin', 'is_superuser')
    list_filter = ('is_admin', 'is_superuser')
    search_fields = ('username', 'email')

admin.site.register(User, CustomUserAdmin)
admin.site.register(BlogSetting)