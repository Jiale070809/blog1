from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm, PasswordChangeForm
from django.contrib.auth import get_user_model
from users.models import BlogSetting
from django.core.exceptions import ValidationError
from .models import User, EmailVerifyCode


User = get_user_model()


class RegisterForm(forms.ModelForm):
    email = forms.EmailField(label='邮箱', widget=forms.EmailInput(attrs={'class': 'form-control'}))
    code = forms.CharField(label='验证码', max_length=6, widget=forms.TextInput(attrs={'class': 'form-control'}))
    password1 = forms.CharField(label='密码', widget=forms.PasswordInput(attrs={'class': 'form-control'}))
    password2 = forms.CharField(label='确认密码', widget=forms.PasswordInput(attrs={'class': 'form-control'}))
    nickname = forms.CharField(label='昵称', required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))

    class Meta:
        model = User
        fields = ('email', 'nickname')

    def clean_email(self):
        """验证邮箱是否已注册"""
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise ValidationError('该邮箱已注册！')
        return email

    def clean_code(self):
        """验证验证码"""
        email = self.cleaned_data.get('email')
        code = self.cleaned_data.get('code')
        if not email or not code:
            raise ValidationError('请填写邮箱和验证码！')

        # 查找未使用且未过期的验证码
        try:
            verify_code = EmailVerifyCode.objects.get(email=email, code=code, is_used=False)
            if verify_code.is_expired():
                raise ValidationError('验证码已过期！')
            return code
        except EmailVerifyCode.DoesNotExist:
            raise ValidationError('验证码错误！')

    def clean(self):
        """验证两次密码一致"""
        cleaned_data = super().clean()
        pwd1 = cleaned_data.get('password1')
        pwd2 = cleaned_data.get('password2')
        if pwd1 != pwd2:
            raise ValidationError('两次密码输入不一致！')
        return cleaned_data


# 登录表单（邮箱+验证码/密码）
class LoginForm(forms.Form):
    email = forms.EmailField(label='邮箱', widget=forms.EmailInput(attrs={'class': 'form-control'}))
    # 支持两种登录方式：密码/验证码
    password = forms.CharField(label='密码', required=False,
                               widget=forms.PasswordInput(attrs={'class': 'form-control'}))
    code = forms.CharField(label='验证码', required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))

    def clean(self):
        """验证登录方式"""
        cleaned_data = super().clean()
        email = cleaned_data.get('email')
        password = cleaned_data.get('password')
        code = cleaned_data.get('code')

        if not email:
            raise ValidationError('请填写邮箱！')

        # 必须选择一种登录方式
        if not password and not code:
            raise ValidationError('请填写密码或验证码！')

        # 验证验证码（如果选择验证码登录）
        if code:
            try:
                verify_code = EmailVerifyCode.objects.get(email=email, code=code, is_used=False)
                if verify_code.is_expired():
                    raise ValidationError('验证码已过期！')
                # 标记验证码为已使用
                verify_code.is_used = True
                verify_code.save()
            except EmailVerifyCode.DoesNotExist:
                raise ValidationError('验证码错误！')

        return cleaned_data


class CustomUserChangeForm(UserChangeForm):
    """用户信息编辑表单"""
    password = None  # 隐藏密码字段
    avatar = forms.ImageField(required=False, widget=forms.FileInput(attrs={'class': 'form-control-file'}))
    bio = forms.CharField(required=False, widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}))
    username = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control'}))
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={'class': 'form-control'}))

    class Meta:
        model = User
        fields = ('username', 'email', 'avatar', 'bio')

class BlogSettingForm(forms.ModelForm):
    """博客设置表单"""
    title = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control'}))
    description = forms.CharField(required=False, widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}))
    background = forms.ImageField(required=False, widget=forms.FileInput(attrs={'class': 'form-control-file'}))
    theme = forms.ChoiceField(widget=forms.Select(attrs={'class': 'form-control'}), choices=BlogSetting._meta.get_field('theme').choices)

    class Meta:
        model = BlogSetting
        fields = ('title', 'description', 'background', 'theme')

class CustomPasswordChangeForm(PasswordChangeForm):
    """密码修改表单"""
    old_password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control'}))
    new_password1 = forms.CharField(label='新密码', widget=forms.PasswordInput(attrs={'class': 'form-control'}))
    new_password2 = forms.CharField(label='确认新密码', widget=forms.PasswordInput(attrs={'class': 'form-control'}))

    class Meta:
        model = User
        fields = ('old_password', 'new_password1', 'new_password2')