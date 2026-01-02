"""
URL configuration for blog project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from articles.views import ArticleListView, UserArticleListView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', ArticleListView.as_view(), name='home'),  # 首页
    path('users/', include('users.urls')),  # 用户路由
    path('articles/', include('articles.urls')),  # 文章路由
    path('comments/', include('comments.urls')),  # 评论路由
    # path('accounts/', include('allauth.urls')),  # 第三方登录
    # path('search/', include('haystack.urls')),  # 搜索
    path('blog/<str:username>/', UserArticleListView.as_view(), name='user_blog'),
]

# 开发环境媒体文件访问
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)