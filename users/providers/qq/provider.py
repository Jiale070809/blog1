# users/providers/qq/provider.py
from allauth.socialaccount.providers.base import ProviderAccount
from allauth.socialaccount.providers.oauth2.provider import OAuth2Provider

class QQAccount(ProviderAccount):
    def get_profile_url(self):
        return None

    def get_avatar_url(self):
        return self.account.extra_data.get('figureurl_qq_2') or self.account.extra_data.get('figureurl_qq_1')

    def to_str(self):
        return self.account.extra_data.get('nickname', super().to_str())

class QQProvider(OAuth2Provider):
    id = 'qq'
    name = 'QQ'
    account_class = QQAccount

    def get_default_scope(self):
        return ['get_user_info']

    def extract_uid(self, data):
        return str(data['openid'])

    def extract_common_fields(self, data):
        return {
            'username': data.get('nickname'),
            'email': '',  # QQ登录默认无邮箱，需后续绑定
            'nickname': data.get('nickname'),
        }

provider_classes = [QQProvider]