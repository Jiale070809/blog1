from django.urls import path
from comments import views

app_name = 'comments'

urlpatterns = [
    # 评论列表
    path('article/<int:article_id>/', views.comment_list_view, name='list'),
    # 发布评论
    path('article/<int:article_id>/create/', views.comment_create_view, name='create'),
    # 评论点赞
    path('<int:comment_id>/like/', views.comment_like_view, name='like'),
    # 评论删除
    path('<int:comment_id>/delete/', views.comment_delete_view, name='delete'),
    # 回复评论
    path('reply/', views.reply_comment_view, name='reply'),
]