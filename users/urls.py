from django.urls import path
from django.contrib.auth import views as auth_views
from users import views

app_name = 'users'

urlpatterns = [
    # 注册
    path('register/', views.RegisterView.as_view(), name='register'),
    # 登录（使用Django内置视图）
    path('login/', auth_views.LoginView.as_view(template_name='users/login.html'), name='login'),
    # 登出（使用Django内置视图）
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    # 个人资料
    path('profile/', views.profile_view, name='profile'),
    # 博客设置
    path('blog-setting/', views.blog_setting_view, name='blog_setting'),
    # 密码修改
    path('change-password/', views.change_password_view, name='change_password'),
    # 密码重置
    # path('password-reset/', views.custom_password_reset_view, name='password_reset'),
    # path('password-reset/done/', auth_views.PasswordResetDoneView.as_view(template_name='users/password_reset_done.html'), name='password_reset_done'),
    # path('password-reset-confirm/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(template_name='users/password_reset_confirm.html'), name='password_reset_confirm'),
    # path('password-reset-complete/', auth_views.PasswordResetCompleteView.as_view(template_name='users/password_reset_complete.html'), name='password_reset_complete'),

    path('send-code/', views.send_code_view, name='send_code'),
]