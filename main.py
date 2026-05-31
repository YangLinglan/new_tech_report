#!/usr/bin/env python3
"""
AI 周报主入口 — 每周自动抓取 AI 新技术动态并发送邮件
用法:
    python main.py --once      # 手动运行一次
    python main.py --test      # 测试邮箱配置
    python main.py --daemon    # 守护进程模式，每周一定时发送
    python main.py --week      # 立即运行并发送本周报告

依赖: pip install -r requirements.txt
配置: 复制 .env.example 为 .env 并填写邮箱和代理信息
"""
import os
import sys
import argparse
import time
from pathlib import Path

# 加载 .env 文件
from dotenv import load_dotenv
load_dotenv()

# 加载 config.yaml
import yaml
CONFIG_PATH = Path(__file__).parent / "config.yaml"
with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    config = yaml.safe_load(f)


def run_report():
    """执行一次完整的周报抓取与发送流程"""
    from utils.rate_limiter import RateLimiter
    from fetchers.base import BaseFetcher
    from fetchers.github_trending import GitHubTrendingFetcher
    from fetchers.ai_news import AINewsFetcher
    from formatter.report import build_report
    from sender.email_sender import EmailSender

    rate_cfg = config.get("rate_limit", {})
    report_cfg = config.get("report", {})

    # 初始化
    limiter = RateLimiter(
        min_interval=rate_cfg.get("min_interval", 2.5),
        max_retries=rate_cfg.get("max_retries", 3),
        backoff_base=rate_cfg.get("backoff_base", 2),
    )
    fetcher = BaseFetcher(limiter)

    lookback = config.get("lookback_days", 7)
    max_gh = report_cfg.get("max_github_projects", 15)
    max_news = report_cfg.get("max_news_items", 10)

    # ========== 步骤 1: 抓取 GitHub 热门项目 ==========
    print("=" * 60)
    print("  📡 步骤 1/3: 抓取 GitHub 热门 AI 项目")
    print("=" * 60)
    gh_fetcher = GitHubTrendingFetcher(fetcher)
    github_projects = gh_fetcher.fetch(max_items=max_gh)
    print(f"  🎯 最终筛选出 {len(github_projects)} 个 GitHub 项目\n")

    # ========== 步骤 2: 抓取 AI 新闻 ==========
    print("=" * 60)
    print("  📡 步骤 2/3: 抓取 AI 新闻与讨论")
    print("=" * 60)
    news_fetcher = AINewsFetcher(fetcher, lookback_days=lookback)
    news_items = news_fetcher.fetch(max_items=max_news)
    print(f"  🎯 最终筛选出 {len(news_items)} 条 AI 新闻\n")

    if not github_projects and not news_items:
        print("❌ 没有获取到任何数据，请检查网络连接或代理设置")
        return

    # ========== 步骤 3: 生成报告并发送 ==========
    print("=" * 60)
    print("  📧 步骤 3/3: 生成报告并发送邮件")
    print("=" * 60)
    html = build_report(github_projects, news_items)

    sender = EmailSender()
    sender.send_report(html)


def run_test_email():
    """测试邮箱配置"""
    from sender.email_sender import send_test_email

    print("=" * 60)
    print("  📧 测试邮箱配置")
    print("=" * 60)

    sender_email = os.getenv("EMAIL_SENDER", "")
    password = os.getenv("EMAIL_PASSWORD", "")
    receiver = os.getenv("EMAIL_RECEIVER", sender_email)

    if not sender_email or not password:
        print("❌ 请先在 .env 文件中配置 EMAIL_SENDER 和 EMAIL_PASSWORD")
        print("   复制 .env.example → .env 并填写你的 Outlook 邮箱信息")
        return

    print(f"  发件人: {sender_email}")
    print(f"  收件人: {receiver}")
    send_test_email(sender_email, password, receiver)


def run_daemon():
    """守护进程模式 — 每周定时执行"""
    import schedule

    cron = config.get("schedule", {}).get("cron", "0 9 * * 1")
    # schedule 库的 cron 格式: day_of_week 用 0-6, 0=sunday
    # 用户配置的 cron "0 9 * * 1" 表示周一 9 点
    # schedule 使用 schedule.every().monday.at("09:00")

    print("🕐 启动守护进程模式")
    print(f"   将在每周一 09:00 自动执行 AI 周报抓取与发送")
    print(f"   按 Ctrl+C 退出")
    print()

    schedule.every().monday.at("09:00").do(run_report)

    # 启动时先询问是否立即执行一次
    print("💡 提示: 按 Ctrl+C 退出守护模式")
    print("   如需立即发送本周报告，请保持终端运行（将在周一自动执行）\n")

    while True:
        schedule.run_pending()
        time.sleep(60)


def main():
    parser = argparse.ArgumentParser(
        description="AI 周报助手 — 每周自动推送 AI 新技术动态到邮箱",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python main.py --once      手动运行一次完整流程
  python main.py --test      测试邮箱配置是否正确
  python main.py --daemon    启动守护进程（每周一 9:00 自动发送）
  python main.py --week      同 --once，立即生成并发送本周报告
        """,
    )
    parser.add_argument("--once", "-o", action="store_true", help="手动运行一次完整流程")
    parser.add_argument("--week", "-w", action="store_true", help="同 --once，立即发送本周报告")
    parser.add_argument("--test", "-t", action="store_true", help="测试邮箱配置")
    parser.add_argument("--daemon", "-d", action="store_true", help="守护进程模式，每周一定时发送")

    args = parser.parse_args()

    if args.test:
        run_test_email()
    elif args.daemon:
        run_daemon()
    elif args.once or args.week:
        run_report()
    else:
        # 默认：运行一次
        print("💡 未指定参数，默认运行一次完整流程\n")
        run_report()


if __name__ == "__main__":
    main()
