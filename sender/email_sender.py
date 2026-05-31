"""
邮件发送模块 — 通过 Outlook SMTP 发送 HTML 周报
"""
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import Header
from datetime import datetime


class EmailSender:
    """Outlook SMTP 邮件发送器"""

    def __init__(self):
        self.sender = os.getenv("EMAIL_SENDER", "")
        self.password = os.getenv("EMAIL_PASSWORD", "")
        self.receiver = os.getenv("EMAIL_RECEIVER", os.getenv("EMAIL_SENDER", ""))

        if not self.sender or not self.password:
            raise ValueError("请在 .env 文件中设置 EMAIL_SENDER 和 EMAIL_PASSWORD")

    def send_report(self, html_content: str) -> bool:
        """发送 HTML 邮件报告"""
        now = datetime.now()
        week_label = now.strftime("%Y年第%W周")

        # 构建邮件
        msg = MIMEMultipart("alternative")
        msg["Subject"] = Header(f"🤖 AI 周报 — {week_label} ({now.strftime('%Y-%m-%d')})", "utf-8")
        msg["From"] = self.sender
        msg["To"] = self.receiver
        msg["Date"] = now.strftime("%a, %d %b %Y %H:%M:%S +0800")

        msg.attach(MIMEText(html_content, "html", "utf-8"))

        try:
            print(f"📧 正在连接 Outlook SMTP (smtp-mail.outlook.com:587)...")
            with smtplib.SMTP("smtp-mail.outlook.com", 587, timeout=30) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(self.sender, self.password)
                server.sendmail(self.sender, [self.receiver], msg.as_string())
            print(f"✅ 邮件发送成功！收件人: {self.receiver}")
            return True
        except smtplib.SMTPAuthenticationError:
            print("❌ 登录失败：请检查邮箱地址和密码是否正确")
            print("   提示：Outlook/Hotmail 可能需要使用应用密码而非账号密码")
            print("   获取方式：https://account.microsoft.com/security → 安全 → 应用密码")
            return False
        except Exception as e:
            print(f"❌ 邮件发送失败: {e}")
            return False


def send_test_email(sender_email: str, password: str, receiver: str = None) -> bool:
    """发送一封测试邮件，用于验证邮箱配置"""
    if receiver is None:
        receiver = sender_email

    now = datetime.now()
    msg = MIMEMultipart("alternative")
    msg["Subject"] = Header(f"✅ AI 周报测试邮件 — {now.strftime('%Y-%m-%d %H:%M')}", "utf-8")
    msg["From"] = sender_email
    msg["To"] = receiver

    html = f"""
    <h2>AI 周报系统 — 测试邮件</h2>
    <p>如果你能收到这封邮件，说明邮箱配置正确！</p>
    <p>发送时间: {now.strftime('%Y-%m-%d %H:%M:%S')}</p>
    <hr>
    <p style="color:#999;font-size:12px;">AI 周报助手 · 自动发送</p>
    """
    msg.attach(MIMEText(html, "html", "utf-8"))

    try:
        with smtplib.SMTP("smtp-mail.outlook.com", 587, timeout=30) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(sender_email, password)
            server.sendmail(sender_email, [receiver], msg.as_string())
        print(f"✅ 测试邮件发送成功！请检查 {receiver} 的收件箱")
        return True
    except Exception as e:
        print(f"❌ 测试邮件发送失败: {e}")
        return False
