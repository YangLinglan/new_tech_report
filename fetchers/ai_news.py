"""
AI 新闻抓取 — 从多个来源获取本周 AI 新闻
来源：Hacker News、Reddit r/MachineLearning
"""
import re
import time
from datetime import datetime, timedelta
from typing import List
from bs4 import BeautifulSoup
from fetchers.base import BaseFetcher


class AINewsFetcher:
    """抓取 AI 相关新闻和讨论"""

    def __init__(self, fetcher: BaseFetcher, lookback_days: int = 7):
        self.fetcher = fetcher
        self.lookback_days = lookback_days

    def fetch(self, max_items: int = 10) -> List[dict]:
        """从多个来源抓取 AI 新闻"""
        all_items = []

        # 来源 1：Hacker News 搜索
        print("📡 抓取 Hacker News AI 相关文章...")
        hn_items = self._fetch_hackernews()
        all_items.extend(hn_items)
        print(f"  ✓ HN 获取到 {len(hn_items)} 篇 AI 相关文章")

        # 间隔一下
        time.sleep(0.5)

        # 来源 2：Reddit r/MachineLearning
        print("📡 抓取 Reddit r/MachineLearning...")
        reddit_items = self._fetch_reddit_ml()
        all_items.extend(reddit_items)
        print(f"  ✓ Reddit 获取到 {len(reddit_items)} 篇帖子")

        # 按分数排序，去重
        all_items.sort(key=lambda x: x.get("score", 0), reverse=True)

        seen = set()
        unique = []
        for item in all_items:
            if item["url"] not in seen:
                seen.add(item["url"])
                unique.append(item)

        return unique[:max_items]

    def _fetch_hackernews(self) -> List[dict]:
        """从 Hacker News Algolia API 搜索 AI 相关文章"""
        items = []
        cutoff = datetime.utcnow() - timedelta(days=self.lookback_days)
        cutoff_ts = cutoff.timestamp()

        keywords = [
            "AI", "LLM", "GPT", "machine learning", "deep learning",
            "transformer", "agent", "open source model", "diffusion",
            "generative AI", "neural network", "langchain", "RAG",
        ]

        for kw in keywords:
            try:
                url = "https://hn.algolia.com/api/v1/search"
                params = {
                    "query": kw,
                    "tags": "story",
                    "hitsPerPage": 15,
                    "numericFilters": f"points>5,created_at_i>{int(cutoff_ts)}",
                }
                data = self.fetcher.get_json(url, params=params, use_cache=False)

                for hit in data.get("hits", []):
                    title = hit.get("title", "")
                    url_val = hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID')}"
                    points = hit.get("points", 0)
                    comments = hit.get("num_comments", 0)
                    created = hit.get("created_at", "")

                    items.append({
                        "title": title,
                        "url": url_val,
                        "score": points,
                        "comments": comments,
                        "source": "Hacker News",
                        "date": created[:10] if created else "",
                    })
                time.sleep(0.3)  # 关键词之间小间隔
            except Exception as e:
                print(f"  ⚠ HN 搜索 '{kw}' 失败: {e}")

        # HN 按分数去重
        seen_titles = set()
        unique = []
        for item in sorted(items, key=lambda x: x["score"], reverse=True):
            title_lower = item["title"].lower()
            if title_lower not in seen_titles:
                seen_titles.add(title_lower)
                unique.append(item)
        return unique

    def _fetch_reddit_ml(self) -> List[dict]:
        """从 Reddit r/MachineLearning 抓取热帖"""
        items = []
        cutoff = datetime.utcnow() - timedelta(days=self.lookback_days)

        # Reddit 要求 User-Agent 格式: <platform>:<app_id>:<version> (by /u/<username>)
        reddit_ua = "python:ai_weekly_report:v1.0 (by /u/ai_report_bot)"

        try:
            url = "https://www.reddit.com/r/MachineLearning/hot.json"
            params = {"limit": 50}
            data = self.fetcher.get_json(url, params=params,
                                         headers={"User-Agent": reddit_ua},
                                         use_cache=False)

            for post in data.get("data", {}).get("children", []):
                pdata = post["data"]
                created = datetime.utcfromtimestamp(pdata.get("created_utc", 0))
                if created < cutoff:
                    continue

                title = pdata.get("title", "")
                score = pdata.get("score", 0)
                comments = pdata.get("num_comments", 0)
                permalink = f"https://www.reddit.com{pdata.get('permalink', '')}"
                url_val = pdata.get("url", permalink)

                # 收集带标签的帖子 + 高分帖
                if any(tag in title for tag in ["[D]", "[Discussion]", "[R]", "[Research]", "[N]", "[News]", "[P]", "[Project]"]):
                    items.append({
                        "title": title,
                        "url": url_val,
                        "score": score,
                        "comments": comments,
                        "source": "Reddit r/ML",
                        "date": created.strftime("%Y-%m-%d"),
                    })
                elif score >= 30:
                    items.append({
                        "title": title,
                        "url": url_val,
                        "score": score,
                        "comments": comments,
                        "source": "Reddit r/ML",
                        "date": created.strftime("%Y-%m-%d"),
                    })
        except Exception as e:
            print(f"  ⚠ Reddit 抓取失败: {e}")

        return items
