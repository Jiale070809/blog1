from django.core.mail import EmailMultiAlternatives, send_mail
from django.conf import settings
from django.utils.html import strip_tags

def send_notification_email(to_email, subject, html_content):
    """发送HTML格式的通知邮件"""
    text_content = strip_tags(html_content)  # 纯文本内容（备用）
    msg = EmailMultiAlternatives(
        subject=subject,
        body=text_content,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[to_email]
    )
    msg.attach_alternative(html_content, "text/html")
    try:
        msg.send()
        return True
    except Exception as e:
        print(f"邮件发送失败：{e}")
        return False

def send_password_reset_email(to_email, reset_url):
    """发送密码重置邮件"""
    subject = "【我的博客】密码重置链接"
    html_content = f"""
    <p>你好！</p>
    <p>你请求重置博客账户的密码，请点击以下链接完成重置：</p>
    <p><a href="{reset_url}">{reset_url}</a></p>
    <p>该链接有效期为1小时，若未请求重置，请忽略此邮件。</p>
    """
    return send_notification_email(to_email, subject, html_content)

def send_verify_code_email(email, code):
    """发送邮箱验证码"""
    subject = '【我的博客】验证码'
    message = f'你的验证码是：{code}，有效期5分钟，请妥善保管，切勿泄露给他人！'
    from_email = settings.DEFAULT_FROM_EMAIL
    recipient_list = [email]
    try:
        send_mail(subject, message, from_email, recipient_list)
        return True
    except Exception as e:
        print(f'发送验证码失败：{e}')
        return False