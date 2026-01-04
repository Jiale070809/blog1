from django.urls import path
from articles import views

app_name = 'articles'

urlpatterns = [
    # 文章列表
    path('', views.ArticleListView.as_view(), name='list'),
    # 文章详情
    path('<int:pk>/', views.ArticleDetailView.as_view(), name='detail'),
    # 文章创建
    path('create/', views.ArticleCreateView.as_view(), name='create'),
    # 文章编辑
    path('<int:pk>/update/', views.ArticleUpdateView.as_view(), name='update'),
    # 文章删除
    path('<int:pk>/delete/', views.ArticleDeleteView.as_view(), name='delete'),
    # 草稿列表
    path('drafts/', views.draft_list_view, name='draft_list'),
    # 分类管理
    path('categories/', views.category_list_view, name='category_list'),
    path('categories/create/', views.category_create_view, name='category_create'),
    path('categories/<int:pk>/update/', views.category_update_view, name='category_update'),
    path('categories/<int:pk>/delete/', views.category_delete_view, name='category_delete'),
    path('categories/<int:category_id>/filter/', views.category_filter_view, name='category_filter'),
    # 标签管理
    path('tags/', views.tag_list_view, name='tag_list'),
    path('tags/create/', views.tag_create_view, name='tag_create'),
    path('tags/<int:pk>/update/', views.tag_update_view, name='tag_update'),
    path('tags/<int:pk>/delete/', views.tag_delete_view, name='tag_delete'),
    path('tags/<int:tag_id>/filter/', views.tag_filter_view, name='tag_filter'),
    # 文章点赞
    path('<int:pk>/like/', views.article_like_view, name='like'),
    # 图片上传
    path('upload/image/', views.upload_image_view, name='upload_image'),
    path('search/', views.article_search_view, name='search'),
]
