#!/usr/bin/env python3
"""
AI 周报 — 抓取过去一周 AI 领域新技术动态，翻译为中文并发送到邮箱

用法:
    python main.py              # 抓取过去一周的数据，生成报告并发送
    python main.py --test       # 测试邮箱配置
    python main.py --days 14    # 抓取过去 14 天

依赖: pip install -r requirements.txt
配置: 复制 .env.example 为 .env 并填写邮箱信息
"""
import os
import sys
import argparse
from pathlib import Path

# Windows 下强制 UTF-8 输出
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from dotenv import load_dotenv
load_dotenv()

import yaml
CONFIG_PATH = Path(__file__).parent / "config.yaml"
with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    config = yaml.safe_load(f)


def run_report(days: int = None):
    """执行周报抓取、翻译、发送"""
    from utils.rate_limiter import RateLimiter
    from fetchers.base import BaseFetcher
    from fetchers.github_trending import GitHubTrendingFetcher
    from fetchers.ai_news import AINewsFetcher
    from formatter.report import build_report
    from sender.email_sender import EmailSender

    rate_cfg = config.get("rate_limit", {})
    report_cfg = config.get("report", {})

    lookback = days or config.get("lookback_days", 7)
    max_gh = report_cfg.get("max_github_projects", 15)
    max_news = report_cfg.get("max_news_items", 10)

    limiter = RateLimiter(
        min_interval=rate_cfg.get("min_interval", 2.5),
        max_retries=rate_cfg.get("max_retries", 3),
        backoff_base=rate_cfg.get("backoff_base", 2),
    )
    fetcher = BaseFetcher(limiter)

    # ===== 步骤 1: GitHub =====
    print("=" * 60)
    print(f"  🔥 步骤 1/4: 抓取 GitHub 热门 AI 项目")
    print("=" * 60)
    gh_fetcher = GitHubTrendingFetcher(fetcher)
    github_projects = gh_fetcher.fetch(max_items=max_gh)
    print(f"  🎯 最终筛选出 {len(github_projects)} 个项目\n")

    # ===== 步骤 2: 新闻 =====
    print("=" * 60)
    print(f"  📰 步骤 2/4: 抓取 AI 新闻与讨论")
    print("=" * 60)
    news_fetcher = AINewsFetcher(fetcher, lookback_days=lookback)
    news_items = news_fetcher.fetch(max_items=max_news)
    print(f"  🎯 最终筛选出 {len(news_items)} 条新闻\n")

    if not github_projects and not news_items:
        print("❌ 没有获取到任何数据，请检查网络连接或代理设置")
        return

    # ===== 步骤 3: 翻译 =====
    print("=" * 60)
    print(f"  🌐 步骤 3/4: 翻译为中文")
    print("=" * 60)
    try:
        from utils.translator import translate_github_projects, translate_news_items
        github_projects = translate_github_projects(github_projects)
        news_items = translate_news_items(news_items)
        print(f"  ✅ 翻译完成\n")
    except Exception as e:
        print(f"  ⚠ 翻译失败，将使用原文: {e}\n")

    # ===== 步骤 4: 发送 =====
    print("=" * 60)
    print(f"  📧 步骤 4/4: 生成报告并发送邮件")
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
        print("   复制 .env.example → .env 并填写你的邮箱信息")
        return

    print(f"  发件人: {sender_email}")
    print(f"  收件人: {receiver}")
    send_test_email(sender_email, password, receiver)


def main():
    parser = argparse.ArgumentParser(
        description="AI 周报 — 抓取过去一周 AI 领域新技术动态，翻译为中文并发送到邮箱",
    )
    parser.add_argument("--test", "-t", action="store_true", help="测试邮箱配置是否正确")
    parser.add_argument("--days", "-d", type=int, default=None,
                        help=f"回溯天数（默认 {config.get('lookback_days', 7)} 天）")

    args = parser.parse_args()

    if args.test:
        run_test_email()
    else:
        run_report(days=args.days)


if __name__ == "__main__":
    main()
