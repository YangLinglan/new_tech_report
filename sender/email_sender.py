"""
邮件发送模块 — 支持 Gmail / Outlook / QQ 等多种 SMTP 邮箱，支持 SOCKS5 代理
"""
import os
import re
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import Header
from datetime import datetime


# 各邮箱 SMTP 配置
SMTP_CONFIGS = {
    "gmail.com":   {"host": "smtp.gmail.com",       "port": 587},
    "outlook.com": {"host": "smtp-mail.outlook.com", "port": 587},
    "hotmail.com": {"host": "smtp-mail.outlook.com", "port": 587},
    "live.com":    {"host": "smtp-mail.outlook.com", "port": 587},
    "qq.com":      {"host": "smtp.qq.com",           "port": 587},
    "163.com":     {"host": "smtp.163.com",          "port": 465},
    "126.com":     {"host": "smtp.126.com",          "port": 465},
    "yeah.net":    {"host": "smtp.yeah.net",         "port": 465},
}


def _detect_smtp(email: str) -> tuple[str, int]:
    """根据邮箱地址自动检测 SMTP 服务器"""
    for domain, cfg in SMTP_CONFIGS.items():
        if email.lower().endswith("@" + domain):
            return cfg["host"], cfg["port"]
    return "smtp.gmail.com", 587


def _detect_socks_proxy() -> tuple[str, int] | None:
    """自动检测 SOCKS5 代理（常见于 Clash / v2ray）"""
    # 检查常见的 SOCKS5 代理端口
    common_socks = [
        ("127.0.0.1", 7890),   # Clash 默认
        ("127.0.0.1", 7891),   # Clash 备用
        ("127.0.0.1", 1080),   # 通用 SOCKS5
        ("127.0.0.1", 10808),  # v2ray
        ("127.0.0.1", 11080),  # 某些机场
    ]

    # 1. 先检查环境变量
    http_proxy = os.getenv("HTTP_PROXY", "") or os.getenv("http_proxy", "")
    for var in ["SOCKS_PROXY", "socks_proxy", "ALL_PROXY", "all_proxy"]:
        socks_proxy = os.getenv(var, "")
        if socks_proxy:
            m = re.match(r"socks5h?://([^:]+):(\d+)", socks_proxy)
            if m:
                return m.group(1), int(m.group(2))

    # 2. HTTP_PROXY 可能是 SOCKS5 代理（某些机场的配置）
    if http_proxy:
        m = re.match(r"https?://([^:]+):(\d+)", http_proxy)
        if m:
            host, port = m.group(1), int(m.group(2))
            # 常见 SOCKS 端口才返回，避免误判
            if port in [p for _, p in common_socks]:
                return host, port

    # 3. 尝试连接常见端口
    import socket
    for host, port in common_socks:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(0.5)
            s.connect((host, port))
            s.close()
            return host, port
        except Exception:
            continue
    return None


def _get_provider_tips(host: str) -> str:
    """根据 SMTP 服务器给出密码获取提示"""
    if "gmail" in host:
        return (
            "   Gmail 应用密码获取方式：\n"
            "   1. 打开 https://myaccount.google.com/security\n"
            "   2. 开启\"两步验证\"（如未开启）\n"
            "   3. 搜索\"应用专用密码\" → 创建 → 选择\"邮件\"和\"其他\"\n"
            "   4. 将生成的 16 位密码填入 .env 的 EMAIL_PASSWORD\n"
            "   5. 如果连接超时，需要在 .env 中配置代理（见 .env.example）"
        )
    elif "outlook" in host:
        return (
            "   Outlook 已禁用 SMTP 基础认证，建议换用 Gmail 或 QQ 邮箱"
        )
    elif "qq" in host:
        return (
            "   QQ 邮箱授权码获取：\n"
            "   1. 登录 QQ 邮箱 → 设置 → 账户\n"
            "   2. 找到 POP3/SMTP 服务 → 开启 → 发短信获取授权码\n"
            "   3. 授权码填入 .env 的 EMAIL_PASSWORD"
        )
    elif "163" in host or "126" in host or "yeah" in host:
        return (
            "   网易邮箱授权码获取：\n"
            "   1. 登录邮箱 → 设置 → POP3/SMTP/IMAP\n"
            "   2. 开启 SMTP 服务 → 获取授权码\n"
            "   3. 填入 .env 的 EMAIL_PASSWORD"
        )
    return ""


def _try_send_via_proxy(host: str, port: int, sender: str, password: str,
                        receiver: str, msg_bytes: str, timeout: int = 30) -> bool:
    """通过 SOCKS5 代理发送邮件"""
    import socks as socks_mod
    import socket

    socks_addr = _detect_socks_proxy()
    if not socks_addr:
        return False

    # 先解析 DNS（因为 SOCKS5 代理可能不支持远程 DNS）
    try:
        ip = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)[0][4][0]
    except Exception:
        ip = host  # 解析失败，用域名试试

    try:
        print(f"  🔗 通过 SOCKS5 代理 {socks_addr[0]}:{socks_addr[1]} 连接 {host}:{port}...")

        # 保存原始 socket
        old_socket = socket.socket

        # 设置全局 SOCKS 代理
        socks_mod.set_default_proxy(socks_mod.SOCKS5, socks_addr[0], socks_addr[1])
        socket.socket = socks_mod.socksocket

        try:
            server = smtplib.SMTP(ip, port, timeout=timeout)
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(sender, password)
            server.sendmail(sender, [receiver], msg_bytes)
            server.quit()
            return True
        finally:
            socket.socket = old_socket
    except ImportError:
        return False
    except Exception as e:
        print(f"  ⚠ 代理发送失败: {e}")
        return False


def _send_mail(host: str, port: int, sender: str, password: str,
               receiver: str, msg_bytes: str) -> bool:
    """发送邮件，先直连，失败再尝试 SOCKS5 代理"""
    # 方式 1：直连
    try:
        print(f"  🔗 直连 SMTP ({host}:{port})...")
        with smtplib.SMTP(host, port, timeout=15) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(sender, password)
            server.sendmail(sender, [receiver], msg_bytes)
        return True
    except (TimeoutError, ConnectionRefusedError, OSError):
        print("  ⚠ 直连失败，尝试通过代理...")

        # 方式 2：SOCKS5 代理
        socks_addr = _detect_socks_proxy()
        if socks_addr:
            result = _try_send_via_proxy(host, port, sender, password, receiver, msg_bytes)
            if result:
                return True
        print("  ❌ 所有连接方式均失败，请检查网络和代理设置")
        return False
    except Exception as e:
        raise e


class EmailSender:
    """SMTP 邮件发送器，自动适配 Gmail/Outlook/QQ 等，支持 SOCKS5 代理"""

    def __init__(self):
        self.sender = os.getenv("EMAIL_SENDER", "")
        self.password = os.getenv("EMAIL_PASSWORD", "")
        self.receiver = os.getenv("EMAIL_RECEIVER", os.getenv("EMAIL_SENDER", ""))

        if not self.sender or not self.password:
            raise ValueError("请在 .env 文件中设置 EMAIL_SENDER 和 EMAIL_PASSWORD")

        self.smtp_host, self.smtp_port = _detect_smtp(self.sender)

    def send_report(self, html_content: str) -> bool:
        """发送 HTML 邮件报告"""
        now = datetime.now()
        week_label = now.strftime("%Y年第%W周")

        msg = MIMEMultipart("alternative")
        msg["Subject"] = Header(f"🤖 AI 周报 — {week_label} ({now.strftime('%Y-%m-%d')})", "utf-8")
        msg["From"] = self.sender
        msg["To"] = self.receiver
        msg["Date"] = now.strftime("%a, %d %b %Y %H:%M:%S +0800")

        msg.attach(MIMEText(html_content, "html", "utf-8"))

        try:
            print(f"📧 正在连接 SMTP ({self.smtp_host}:{self.smtp_port})...")
            if _send_mail(self.smtp_host, self.smtp_port,
                          self.sender, self.password,
                          self.receiver, msg.as_string()):
                print(f"✅ 邮件发送成功！收件人: {self.receiver}")
                return True
            return False
        except smtplib.SMTPAuthenticationError:
            print("❌ 登录失败：邮箱或密码错误")
            print(_get_provider_tips(self.smtp_host))
            return False
        except Exception as e:
            print(f"❌ 邮件发送失败: {e}")
            return False


def send_test_email(sender_email: str, password: str, receiver: str = None) -> bool:
    """发送一封测试邮件，用于验证邮箱配置"""
    if receiver is None:
        receiver = sender_email

    smtp_host, smtp_port = _detect_smtp(sender_email)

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
        print(f"📧 正在连接 SMTP ({smtp_host}:{smtp_port})...")
        if _send_mail(smtp_host, smtp_port, sender_email, password, receiver, msg.as_string()):
            print(f"✅ 测试邮件发送成功！请检查 {receiver} 的收件箱")
            return True
        return False
    except smtplib.SMTPAuthenticationError:
        print("❌ 登录失败：邮箱或密码错误")
        print(_get_provider_tips(smtp_host))
        return False
    except Exception as e:
        print(f"❌ 测试邮件发送失败: {e}")
        return False
