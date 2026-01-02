# users/providers/weixin/provider.py
from allauth.socialaccount.providers.base import ProviderAccount
from allauth.socialaccount.providers.oauth2.provider import OAuth2Provider

class WeixinAccount(ProviderAccount):
    def get_profile_url(self):
        return None

    def get_avatar_url(self):
        return self.account.extra_data.get('headimgurl')

    def to_str(self):
        return self.account.extra_data.get('nickname', super().to_str())

class WeixinProvider(OAuth2Provider):
    id = 'weixin'
    name = '微信'
    account_class = WeixinAccount

    def get_default_scope(self):
        return ['snsapi_login']

    def extract_uid(self, data):
        return str(data['openid'])

    def extract_common_fields(self, data):
        return {
            'username': data.get('nickname'),
            'email': '',  # 微信登录默认无邮箱，需后续绑定
            'nickname': data.get('nickname'),
        }

provider_classes = [WeixinProvider]