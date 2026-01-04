from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm, PasswordChangeForm
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import User, EmailVerifyCode, BlogSetting

User = get_user_model()


class RegisterForm(forms.ModelForm):
    """注册表单（增强验证+友好提示）"""
    email = forms.EmailField(
        label='邮箱',
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': '请输入常用邮箱（用于登录）',
            'required': 'required'
        })
    )
    code = forms.CharField(
        label='验证码',
        max_length=6,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '请输入6位验证码',
            'required': 'required'
        })
    )
    password1 = forms.CharField(
        label='密码',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': '至少8位，包含字母和数字',
            'required': 'required'
        })
    )
    password2 = forms.CharField(
        label='确认密码',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': '请再次输入密码',
            'required': 'required'
        })
    )
    nickname = forms.CharField(
        label='昵称',
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '请输入您的昵称（选填）'
        })
    )

    class Meta:
        model = User
        fields = ('email', 'nickname')

    def clean_email(self):
        """验证邮箱是否已注册"""
        email = self.cleaned_data.get('email', '').strip()
        if not email:
            raise ValidationError('邮箱不能为空！')

        if User.objects.filter(email=email).exists():
            raise ValidationError('该邮箱已注册，请直接登录！')
        return email

    def clean_code(self):
        """验证验证码（增强有效期验证）"""
        email = self.cleaned_data.get('email')
        code = self.cleaned_data.get('code', '').strip()

        if not code:
            raise ValidationError('验证码不能为空！')

        # 验证码有效期10分钟
        valid_time = timezone.now() - timezone.timedelta(minutes=10)
        try:
            verify_code = EmailVerifyCode.objects.get(
                email=email,
                code=code,
                is_used=False,
                create_time__gte=valid_time  # 只验证10分钟内的验证码
            )
            return code
        except EmailVerifyCode.DoesNotExist:
            raise ValidationError('验证码错误、已过期或已使用！')

    def clean_password1(self):
        """密码强度验证"""
        password = self.cleaned_data.get('password1')
        if len(password) < 8:
            raise ValidationError('密码长度不能少于8位！')

        # 简单的密码强度验证（字母+数字）
        if not any(char.isdigit() for char in password) or not any(char.isalpha() for char in password):
            raise ValidationError('密码必须包含字母和数字！')
        return password

    def clean(self):
        """验证两次密码一致"""
        cleaned_data = super().clean()
        pwd1 = cleaned_data.get('password1')
        pwd2 = cleaned_data.get('password2')

        if pwd1 and pwd2 and pwd1 != pwd2:
            raise ValidationError('两次密码输入不一致，请重新输入！')
        return cleaned_data

    def save(self, commit=True):
        """重写save方法，确保密码加密存储"""
        user = super().save(commit=False)
        email = self.cleaned_data['email']
        password = self.cleaned_data['password1']

        # 用邮箱作为用户名（保持登录逻辑一致）
        user.username = email
        # 加密密码（关键！）
        user.set_password(password)

        if commit:
            user.save()
            # 标记验证码为已使用
            code = self.cleaned_data['code']
            EmailVerifyCode.objects.filter(email=email, code=code).update(is_used=True)
        return user


class LoginForm(forms.Form):
    """登录表单（修复验证码验证逻辑+增强错误提示）"""
    email = forms.EmailField(
        label='邮箱',
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': '请输入登录邮箱',
            'required': 'required'
        })
    )
    password = forms.CharField(
        label='密码',
        required=False,
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': '请输入密码'
        })
    )
    code = forms.CharField(
        label='验证码',
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '请输入6位验证码'
        })
    )

    def clean_email(self):
        """验证邮箱是否已注册"""
        email = self.cleaned_data.get('email', '').strip()
        if not email:
            raise ValidationError('邮箱不能为空！')

        # 登录时检查邮箱是否存在
        if not User.objects.filter(email=email).exists():
            raise ValidationError('该邮箱未注册，请先注册！')
        return email

    def clean_code(self):
        """登录验证码验证（独立逻辑）"""
        email = self.cleaned_data.get('email')
        code = self.cleaned_data.get('code', '').strip()

        # 只有填写了验证码才验证
        if not code:
            return code

        # 验证码有效期10分钟
        valid_time = timezone.now() - timezone.timedelta(minutes=10)
        try:
            verify_code = EmailVerifyCode.objects.get(
                email=email,
                code=code,
                is_used=False,
                create_time__gte=valid_time
            )
            return code
        except EmailVerifyCode.DoesNotExist:
            raise ValidationError('验证码错误、已过期或已使用！')

    def clean(self):
        """验证登录方式（必须选一种）"""
        cleaned_data = super().clean()
        email = cleaned_data.get('email')
        password = cleaned_data.get('password', '').strip()
        code = cleaned_data.get('code', '').strip()

        # 必须选择一种登录方式
        if not password and not code:
            raise ValidationError('请填写密码或验证码进行登录！')

        # 密码登录时验证密码（提前验证，减少视图层逻辑）
        if password:
            user = User.objects.filter(email=email).first()
            if user and not user.check_password(password):
                raise ValidationError('密码错误，请重新输入！')

        return cleaned_data


class CustomUserChangeForm(UserChangeForm):
    """用户信息编辑表单（优化字段+隐藏敏感信息）"""
    password = None  # 隐藏密码字段
    avatar = forms.ImageField(
        label='头像',
        required=False,
        widget=forms.FileInput(attrs={
            'class': 'form-control-file',
            'accept': 'image/*'  # 只允许上传图片
        })
    )
    bio = forms.CharField(
        label='个人简介',
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': '请输入个人简介（选填）'
        })
    )
    username = forms.CharField(
        label='用户名',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'readonly': 'readonly'  # 用户名只读（用邮箱登录）
        })
    )
    email = forms.EmailField(
        label='邮箱',
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'readonly': 'readonly'  # 邮箱不允许修改
        })
    )
    nickname = forms.CharField(
        label='昵称',
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '请输入您的昵称'
        })
    )

    class Meta:
        model = User
        fields = ('username', 'email', 'nickname', 'avatar', 'bio')

    def clean_avatar(self):
        """验证头像大小（可选）"""
        avatar = self.cleaned_data.get('avatar')
        if avatar:
            # 限制头像大小为5MB
            if avatar.size > 5 * 1024 * 1024:
                raise ValidationError('头像文件大小不能超过5MB！')
        return avatar


class BlogSettingForm(forms.ModelForm):
    """博客设置表单（优化字段样式+默认值）"""
    title = forms.CharField(
        label='博客标题',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '请输入博客标题',
            'required': 'required'
        })
    )
    description = forms.CharField(
        label='博客描述',
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': '请输入博客描述（选填）'
        })
    )
    background = forms.ImageField(
        label='博客背景图',
        required=False,
        widget=forms.FileInput(attrs={
            'class': 'form-control-file',
            'accept': 'image/*'
        })
    )
    theme = forms.ChoiceField(
        label='博客主题',
        widget=forms.Select(attrs={'class': 'form-control'}),
        choices=BlogSetting._meta.get_field('theme').choices,
        initial='default'  # 设置默认值
    )

    class Meta:
        model = BlogSetting
        fields = ('title', 'description', 'background', 'theme')

    def clean_background(self):
        """验证背景图大小"""
        background = self.cleaned_data.get('background')
        if background:
            # 限制背景图大小为10MB
            if background.size > 10 * 1024 * 1024:
                raise ValidationError('背景图文件大小不能超过10MB！')
        return background


class CustomPasswordChangeForm(PasswordChangeForm):
    """密码修改表单（优化样式+强度验证）"""
    old_password = forms.CharField(
        label='原密码',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': '请输入原密码',
            'required': 'required'
        })
    )
    new_password1 = forms.CharField(
        label='新密码',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': '至少8位，包含字母和数字',
            'required': 'required'
        })
    )
    new_password2 = forms.CharField(
        label='确认新密码',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': '请再次输入新密码',
            'required': 'required'
        })
    )

    class Meta:
        model = User
        fields = ('old_password', 'new_password1', 'new_password2')

    def clean_new_password1(self):
        """新密码强度验证"""
        new_password = self.cleaned_data.get('new_password1')

        # 密码长度验证
        if len(new_password) < 8:
            raise ValidationError('新密码长度不能少于8位！')

        # 密码强度验证
        if not any(char.isdigit() for char in new_password) or not any(char.isalpha() for char in new_password):
            raise ValidationError('新密码必须包含字母和数字！')

        # 不能与原密码相同
        old_password = self.cleaned_data.get('old_password')
        if old_password and new_password == old_password:
            raise ValidationError('新密码不能与原密码相同！')

        return new_password

    def clean(self):
        """验证两次新密码一致"""
        cleaned_data = super().clean()
        new_pwd1 = cleaned_data.get('new_password1')
        new_pwd2 = cleaned_data.get('new_password2')

        if new_pwd1 and new_pwd2 and new_pwd1 != new_pwd2:
            raise ValidationError('两次输入的新密码不一致，请重新输入！')
        return cleaned_data