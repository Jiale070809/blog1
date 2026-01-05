# users/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import View, CreateView
from django.urls import reverse_lazy
from django.http import JsonResponse
from django.utils import timezone

from .forms import (
    RegisterForm, LoginForm, CustomUserChangeForm,
    BlogSettingForm, CustomPasswordChangeForm
)
from .models import User,EmailVerifyCode, BlogSetting
from utils.email_utils import send_verify_code_email


# 发送验证码接口
def send_code_view(request):
    """AJAX发送邮箱验证码"""
    if request.method == 'POST':
        email = request.POST.get('email')
        if not email:
            return JsonResponse({'status': 'error', 'msg': '请填写邮箱！'})

        # 检查邮箱是否已注册（注册场景）
        is_register = request.POST.get('is_register', 'false') == 'true'
        if is_register and User.objects.filter(email=email).exists():
            return JsonResponse({'status': 'error', 'msg': '该邮箱已注册！'})

        # 检查60秒内是否重复发送
        one_minute_ago = timezone.now() - timezone.timedelta(seconds=60)
        if EmailVerifyCode.objects.filter(email=email, create_time__gte=one_minute_ago).exists():
            return JsonResponse({'status': 'error', 'msg': '60秒内请勿重复发送！'})

        # 生成并发送验证码
        code = EmailVerifyCode.generate_code()
        if send_verify_code_email(email, code):
            # 保存验证码
            EmailVerifyCode.objects.create(email=email, code=code)
            return JsonResponse({'status': 'success', 'msg': '验证码已发送！'})
        else:
            return JsonResponse({'status': 'error', 'msg': '发送失败，请稍后重试！'})
    return JsonResponse({'status': 'error', 'msg': '请求方式错误！'})


# 注册视图
class RegisterView(View):
    template_name = 'users/register.html'

    def get(self, request):
        form = RegisterForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request):
        form = RegisterForm(request.POST)
        if form.is_valid():
            # 创建用户
            email = form.cleaned_data.get('email')
            password = form.cleaned_data.get('password1')
            nickname = form.cleaned_data.get('nickname', '')

            user = User.objects.create_user(
                username=email,  # 用邮箱作为用户名
                email=email,
                password=password,
                nickname=nickname
            )

            # 标记验证码为已使用
            code = form.cleaned_data.get('code')
            EmailVerifyCode.objects.filter(email=email, code=code).update(is_used=True)

            # 创建博客设置
            BlogSetting.objects.get_or_create(
                user=user,)

            # 自动登录
            login(request, user)
            messages.success(request, '注册成功！')
            return redirect('home')
        return render(request, self.template_name, {'form': form})


# 登录视图
class LoginView(View):
    template_name = 'users/login.html'

    def get(self, request):
        form = LoginForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request):
        form = LoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data.get('email')
            password = form.cleaned_data.get('password')
            code = form.cleaned_data.get('code')

            # 验证码登录
            if code:
                user = User.objects.get(email=email)
                login(request, user)
                messages.success(request, '登录成功！')
                return redirect('home')

            # 密码登录
            if password:
                user = authenticate(username=email, password=password)
                if user:
                    login(request, user)
                    messages.success(request, '登录成功！')
                    return redirect('home')
                else:
                    messages.error(request, '密码错误！')

        return render(request, self.template_name, {'form': form})


# 个人资料
@login_required
def profile_view(request):
    if request.method == 'POST':
        form = CustomUserChangeForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, '个人信息更新成功！')
            return redirect('users:profile')
    else:
        form = CustomUserChangeForm(instance=request.user)
    return render(request, 'users/profile.html', {'form': form})


# 博客设置
@login_required
def blog_setting_view(request):
    blog_setting, created = BlogSetting.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        form = BlogSettingForm(request.POST, request.FILES, instance=blog_setting)
        if form.is_valid():
            form.save()
            messages.success(request, '博客设置更新成功！')
            return redirect('users:blog_setting')
    else:
        form = BlogSettingForm(instance=blog_setting)
    return render(request, 'users/blog_setting.html', {'form': form})


# 密码修改
@login_required
def change_password_view(request):
    if request.method == 'POST':
        form = CustomPasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, '密码修改成功！')
            return redirect('users:profile')
    else:
        form = CustomPasswordChangeForm(request.user)
    return render(request, 'users/change_password.html', {'form': form})