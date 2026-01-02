# import oss2
# from django.conf import settings
# from django.core.files.storage import Storage
# from django.utils.deconstruct import deconstructible
#
# @deconstructible
# class OSSStorage(Storage):
#     """阿里云OSS文件存储类"""
#     def __init__(self, access_key_id=None, access_key_secret=None, endpoint=None, bucket_name=None):
#         self.access_key_id = access_key_id or settings.OSS_ACCESS_KEY_ID
#         self.access_key_secret = access_key_secret or settings.OSS_ACCESS_KEY_SECRET
#         self.endpoint = endpoint or settings.OSS_ENDPOINT
#         self.bucket_name = bucket_name or settings.OSS_BUCKET_NAME
#         self.auth = oss2.Auth(self.access_key_id, self.access_key_secret)
#         self.bucket = oss2.Bucket(self.auth, self.endpoint, self.bucket_name)
#
#     def _open(self, name, mode='rb'):
#         """读取文件"""
#         content = self.bucket.get_object(name).read()
#         from io import BytesIO
#         return BytesIO(content)
#
#     def _save(self, name, content):
#         """保存文件"""
#         content.seek(0)
#         self.bucket.put_object(name, content.read())
#         return name
#
#     def exists(self, name):
#         """判断文件是否存在"""
#         return self.bucket.object_exists(name)
#
#     def url(self, name):
#         """获取文件URL"""
#         return f'https://{self.bucket_name}.{self.endpoint}/{name}'
#
#     def delete(self, name):
#         """删除文件"""
#         if self.exists(name):
#             self.bucket.delete_object(name)