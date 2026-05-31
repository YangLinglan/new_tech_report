"""
AI 新闻抓取 — 从多个来源获取本周 AI 新闻
来源：Hacker News、Reddit r/MachineLearning
"""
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

        # 来源 2：Reddit r/MachineLearning
        print("📡 抓取 Reddit r/MachineLearning...")
        reddit_items = self._fetch_reddit_ml()
        all_items.extend(reddit_items)
        print(f"  ✓ Reddit 获取到 {len(reddit_items)} 篇帖子")

        # 按分数排序，去重
        all_items.sort(key=lambda x: x.get("score", 0), reverse=True)

        # 去重（按 URL）
        seen = set()
        unique = []
        for item in all_items:
            if item["url"] not in seen:
                seen.add(item["url"])
                unique.append(item)

        return unique[:max_items]

    def _fetch_hackernews(self) -> List[dict]:
        """从 Hacker News 搜索 AI 相关文章"""
        items = []
        cutoff = datetime.utcnow() - timedelta(days=self.lookback_days)

        try:
            # 使用 Algolia 搜索 API
            url = "https://hn.algolia.com/api/v1/search_by_date"
            params = {
                "query": "artificial intelligence OR machine learning OR LLM OR AI",
                "tags": "story",
                "hitsPerPage": 50,
            }
            data = self.fetcher.get_json(url, params=params, use_cache=False)

            for hit in data.get("hits", []):
                created = datetime.strptime(hit.get("created_at", ""), "%Y-%m-%dT%H:%M:%SZ")
                if created < cutoff:
                    continue

                title = hit.get("title", "")
                url_val = hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID')}"
                points = hit.get("points", 0)
                comments = hit.get("num_comments", 0)

                if points >= 5:  # 只收集 ≥5 分的文章
                    items.append({
                        "title": title,
                        "url": url_val,
                        "score": points,
                        "comments": comments,
                        "source": "Hacker News",
                        "date": created.strftime("%Y-%m-%d"),
                    })
        except Exception as e:
            print(f"  ⚠ HN 抓取失败: {e}")

        return items

    def _fetch_reddit_ml(self) -> List[dict]:
        """从 Reddit r/MachineLearning 抓取热帖"""
        items = []
        cutoff = datetime.utcnow() - timedelta(days=self.lookback_days)

        try:
            # 使用 old.reddit.com 的 JSON API（无需 OAuth）
            url = "https://old.reddit.com/r/MachineLearning/hot.json"
            headers = {"User-Agent": "AI-Weekly-Report/1.0"}
            data = self.fetcher.get_json(url, headers=headers, use_cache=False)

            for post in data.get("data", {}).get("children", []):
                pdata = post["data"]
                created = datetime.utcfromtimestamp(pdata.get("created_utc", 0))
                if created < cutoff:
                    continue

                title = pdata.get("title", "")
                score = pdata.get("score", 0)
                comments = pdata.get("num_comments", 0)
                permalink = f"https://old.reddit.com{pdata.get('permalink', '')}"
                url_val = pdata.get("url", permalink)

                # 过滤掉一些无用的帖子（如本周讨论串）
                if "[D]" in title or "[Discussion]" in title:
                    items.append({
                        "title": title,
                        "url": url_val,
                        "score": score,
                        "comments": comments,
                        "source": "Reddit r/ML",
                        "date": created.strftime("%Y-%m-%d"),
                    })
                elif "[R]" in title or "[Research]" in title:
                    items.append({
                        "title": title,
                        "url": url_val,
                        "score": score,
                        "comments": comments,
                        "source": "Reddit r/ML",
                        "date": created.strftime("%Y-%m-%d"),
                    })
                elif "[N]" in title or "[News]" in title:
                    items.append({
                        "title": title,
                        "url": url_val,
                        "score": score,
                        "comments": comments,
                        "source": "Reddit r/ML",
                        "date": created.strftime("%Y-%m-%d"),
                    })
                elif "[P]" in title or "[Project]" in title:
                    items.append({
                        "title": title,
                        "url": url_val,
                        "score": score,
                        "comments": comments,
                        "source": "Reddit r/ML",
                        "date": created.strftime("%Y-%m-%d"),
                    })
                elif score >= 20:  # 高分帖也收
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
