import os
from pathlib import Path
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 基础路径
BASE_DIR = Path(__file__).resolve().parent.parent

# 安全密钥
SECRET_KEY = os.getenv('SECRET_KEY', 'django-insecure-default-key')

# 调试模式
DEBUG = os.getenv('DEBUG', 'True') == 'True'

ALLOWED_HOSTS = os.getenv('ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',')

# 应用注册
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sites',  # 第三方登录需要

    # 第三方应用
    'rest_framework',
    'django_redis',
    'widget_tweaks',
    'allauth',
    'allauth.account',      # 账号核心功能
    'allauth.socialaccount',# 社交账号登录
    # 注册微信/QQ登录提供商（自定义）
    'users.providers.weixin',
    'users.providers.qq',
    # 'haystack',

    # 自定义应用
    'users',
    'articles',
    'comments',
]

# 中间件
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'blog.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(BASE_DIR, 'templates')],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'blog.wsgi.application'

# 数据库（MySQL）
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'blog',
        'USER':'root',
        'PASSWORD':'Xjl070809',
        'HOST':'127.0.0.1',
        'POST':'3306',
        'OPTIONS': {
            'charset': 'utf8mb4',
            'use_unicode': True,
        },

    }
}

# 缓存（Redis）
CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': os.getenv('REDIS_URL', 'redis://127.0.0.1:6379/1'),
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
        }
    }
}

# 认证配置
AUTH_USER_MODEL = 'users.User'  # 自定义用户模型
AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
    'allauth.account.auth_backends.AuthenticationBackend',  # 第三方登录
]

# allauth核心配置
ACCOUNT_AUTHENTICATION_METHOD = 'email'  # 用邮箱登录（替代用户名）
ACCOUNT_EMAIL_REQUIRED = True            # 注册必须填邮箱
ACCOUNT_USERNAME_REQUIRED = False        # 不需要用户名
ACCOUNT_EMAIL_VERIFICATION = 'optional'  # 邮箱验证：optional(可选)/mandatory(强制)/none(无)
ACCOUNT_LOGOUT_ON_GET = True             # GET请求登出（简化操作）
LOGIN_REDIRECT_URL = '/'                 # 登录后重定向到首页
ACCOUNT_LOGOUT_REDIRECT_URL = '/'        # 登出后重定向到首页
ACCOUNT_SIGNUP_PASSWORD_ENTER_TWICE = True  # 注册时密码输入两次

# 第三方登录配置
SITE_ID = 1
SOCIALACCOUNT_PROVIDERS = {
    # 微信登录配置（需在微信开放平台申请应用）
    'weixin': {
        'APP': {
            'client_id': os.getenv('WEIXIN_APP_ID'),       # 微信开放平台AppID
            'secret': os.getenv('WEIXIN_APP_SECRET'),     # 微信开放平台AppSecret
            'key': ''
        },
        'SCOPE': ['snsapi_login'],  # 微信扫码登录的scope
        'AUTH_PARAMS': {'access_type': 'online'},
    },
    # QQ登录配置（需在QQ互联申请应用）
    'qq': {
        'APP': {
            'client_id': os.getenv('QQ_APP_ID'),           # QQ互联AppID
            'secret': os.getenv('QQ_APP_SECRET'),         # QQ互联AppSecret
            'key': ''
        },
        'SCOPE': ['get_user_info'],
        'AUTH_PARAMS': {'access_type': 'online'},
    }
}

# 媒体文件配置
MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

# 阿里云OSS配置
# OSS_ACCESS_KEY_ID = os.getenv('OSS_ACCESS_KEY_ID')
# OSS_ACCESS_KEY_SECRET = os.getenv('OSS_ACCESS_KEY_SECRET')
# OSS_ENDPOINT = os.getenv('OSS_ENDPOINT', 'oss-cn-hangzhou.aliyuncs.com')
# OSS_BUCKET_NAME = os.getenv('OSS_BUCKET_NAME')
# 替换本地存储为OSS（生产环境启用）
# DEFAULT_FILE_STORAGE = 'utils.oss_storage.OSSStorage'

# 搜索配置（Haystack + Elasticsearch）
HAYSTACK_CONNECTIONS = {
    'default': {
        'ENGINE': 'haystack.backends.elasticsearch7_backend.Elasticsearch7SearchEngine',
        'URL': os.getenv('ES_URL', 'http://127.0.0.1:9200/'),
        'INDEX_NAME': 'blog_index',
    },
}
HAYSTACK_SIGNAL_PROCESSOR = 'haystack.signals.RealtimeSignalProcessor'  # 实时更新索引

# 国际化
LANGUAGE_CODE = 'zh-hans'
TIME_ZONE = 'Asia/Shanghai'
USE_I18N = True
USE_TZ = True

# 静态文件
STATIC_URL = 'static/'
STATICFILES_DIRS = [os.path.join(BASE_DIR, 'static')]
STATIC_ROOT = os.path.join(BASE_DIR, 'static_root')

# 登录跳转配置
LOGIN_URL = '/users/login/'
LOGOUT_REDIRECT_URL = '/'

# 邮件配置（用于密码重置、通知）
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = os.getenv('EMAIL_HOST', 'smtp.qq.com')
EMAIL_PORT = int(os.getenv('EMAIL_PORT', 587))
EMAIL_USE_TLS = True
EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER','your-email@qq.com')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD','your-email-auth-code')
DEFAULT_FROM_EMAIL = EMAIL_HOST_USER

# 默认主键字段类型
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

