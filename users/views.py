from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import View, CreateView
from django.urls import reverse_lazy
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Q

from .forms import (
    RegisterForm, LoginForm, CustomUserChangeForm,
    BlogSettingForm, CustomPasswordChangeForm
)
from .models import User, EmailVerifyCode, BlogSetting
from utils.email_utils import send_verify_code_email


# 发送验证码接口
def send_code_view(request):
    """AJAX发送邮箱验证码"""
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        if not email:
            return JsonResponse({'status': 'error', 'msg': '请填写邮箱！'})

        # 检查邮箱是否已注册（注册场景）
        is_register = request.POST.get('is_register', 'false') == 'true'
        is_login = request.POST.get('is_login', 'false') == 'true'

        # 注册场景：邮箱已存在则报错
        if is_register and User.objects.filter(email=email).exists():
            return JsonResponse({'status': 'error', 'msg': '该邮箱已注册！'})

        # 登录场景：邮箱不存在则报错
        if is_login and not User.objects.filter(email=email).exists():
            return JsonResponse({'status': 'error', 'msg': '该邮箱未注册！'})

        # 检查60秒内是否重复发送
        one_minute_ago = timezone.now() - timezone.timedelta(seconds=60)
        if EmailVerifyCode.objects.filter(email=email, create_time__gte=one_minute_ago).exists():
            return JsonResponse({'status': 'error', 'msg': '60秒内请勿重复发送！'})

        # 生成并发送验证码
        code = EmailVerifyCode.generate_code()
        if send_verify_code_email(email, code):
            # 保存验证码（标记用途：登录/注册）
            EmailVerifyCode.objects.create(
                email=email,
                code=code,
                type='login' if is_login else 'register'
            )
            return JsonResponse({'status': 'success', 'msg': '验证码已发送，有效期10分钟！'})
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
            email = form.cleaned_data.get('email')
            password = form.cleaned_data.get('password1')
            nickname = form.cleaned_data.get('nickname', '')
            code = form.cleaned_data.get('code')

            # 验证验证码（核心修复：注册时验证验证码）
            code_obj = EmailVerifyCode.objects.filter(
                email=email,
                code=code,
                type='register',
                is_used=False,
                create_time__gte=timezone.now() - timezone.timedelta(minutes=10)  # 10分钟有效期
            ).first()

            if not code_obj:
                messages.error(request, '验证码错误或已过期！')
                return render(request, self.template_name, {'form': form})

            # 创建用户（确保密码加密）
            user = User.objects.create_user(
                username=email,  # 用邮箱作为用户名
                email=email,
                password=password,  # create_user自动加密密码
                nickname=nickname
            )

            # 标记验证码为已使用
            code_obj.is_used = True
            code_obj.save()

            # 创建博客设置
            BlogSetting.objects.get_or_create(user=user)

            # 自动登录
            login(request, user)
            messages.success(request, '注册成功！欢迎使用博客！')
            return redirect('home')

        # 表单验证失败，显示错误
        messages.error(request, '注册失败，请检查表单信息！')
        return render(request, self.template_name, {'form': form})


# 登录视图（核心修复：密码登录+验证码登录双逻辑）
class LoginView(View):
    template_name = 'users/login.html'

    def get(self, request):
        # 获取跳转来源
        next_url = request.GET.get('next', 'home')
        form = LoginForm()
        return render(request, self.template_name, {'form': form, 'next': next_url})

    def post(self, request):
        form = LoginForm(request.POST)
        next_url = request.POST.get('next', 'home')  # 登录后跳转页

        if form.is_valid():
            email = form.cleaned_data.get('email')
            password = form.cleaned_data.get('password')
            code = form.cleaned_data.get('code')

            # 1. 验证码登录逻辑（修复）
            if code:
                # 验证验证码有效性
                code_obj = EmailVerifyCode.objects.filter(
                    email=email,
                    code=code,
                    type='login',
                    is_used=False,
                    create_time__gte=timezone.now() - timezone.timedelta(minutes=10)
                ).first()

                if not code_obj:
                    messages.error(request, '验证码错误、已过期或已使用！')
                    return render(request, self.template_name, {'form': form, 'next': next_url})

                # 获取用户并登录
                try:
                    user = User.objects.get(email=email)
                    login(request, user)
                    # 标记验证码为已使用
                    code_obj.is_used = True
                    code_obj.save()
                    messages.success(request, '验证码登录成功！')
                    return redirect(next_url)
                except User.DoesNotExist:
                    messages.error(request, '该邮箱未注册！')
                    return render(request, self.template_name, {'form': form, 'next': next_url})

            # 2. 密码登录逻辑（核心修复）
            if password:
                # 关键：Django 4.x+ authenticate需要传入request参数
                user = authenticate(request, username=email, password=password)

                if user:
                    # 检查用户是否激活（可选）
                    if user.is_active:
                        login(request, user)
                        messages.success(request, '密码登录成功！')
                        return redirect(next_url)
                    else:
                        messages.error(request, '账号已被禁用！')
                else:
                    # 更友好的错误提示
                    messages.error(request, '邮箱或密码错误！')

        # 表单验证失败
        messages.error(request, '登录失败，请检查输入信息！')
        return render(request, self.template_name, {'form': form, 'next': next_url})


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
            messages.error(request, '信息更新失败，请检查表单！')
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
            messages.error(request, '设置更新失败，请检查表单！')
    else:
        form = BlogSettingForm(instance=blog_setting)
    return render(request, 'users/blog_setting.html', {'form': form})


# 密码修改（增强错误提示）
@login_required
def change_password_view(request):
    if request.method == 'POST':
        form = CustomPasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)  # 保持登录状态
            messages.success(request, '密码修改成功！请使用新密码登录！')
            return redirect('users:profile')
        else:
            # 显示密码修改的具体错误
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{form.fields[field].label}：{error}')
    else:
        form = CustomPasswordChangeForm(request.user)
    return render(request, 'users/change_password.html', {'form': form})