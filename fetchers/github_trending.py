"""
GitHub 热门 AI 项目抓取
- GitHub Trending 页面（本周 star 增速最快的项目）
- GitHub Search API（本周新创建的 AI/ML 高 star 仓库）
两路合并，确保不错过新面孔和老项目的爆发式增长
"""
import re
import os
import time
from datetime import datetime, timedelta
from typing import List
from bs4 import BeautifulSoup
from fetchers.base import BaseFetcher


# AI/ML 相关的关键词过滤
AI_KEYWORDS = [
    "ai", "llm", "gpt", "machine-learning", "deep-learning", "neural",
    "nlp", "transformer", "agent", "rag", "langchain", "pytorch",
    "tensorflow", "openai", "chatgpt", "claude", "gemini", "llama",
    "stable-diffusion", "generative", "embedding", "vector", "ml",
    "diffusion", "vision", "text-to", "speech", "whisper", "tokenizer",
    "fine-tune", "fine-tuning", "peft", "lora", "qlora", "moe",
    "multi-modal", "multimodal", "vlm", "ocr", "autonomous",
    "prompt", "copilot", "mcp", "a2a", "robot", "reinforcement",
]

TRENDING_LANGUAGES = ["", "python", "jupyter-notebook", "typescript"]


def is_ai_related(name: str, description: str) -> bool:
    text = f"{name} {description}".lower()
    return any(kw in text for kw in AI_KEYWORDS)


def _parse_int(text: str) -> int:
    """解析字符串中的数字，如 '13,948 stars this week' -> 13948"""
    text = text.replace(",", "")
    m = re.search(r"(\d+)", text)
    return int(m.group(1)) if m else 0


class GitHubTrendingFetcher:

    def __init__(self, fetcher: BaseFetcher):
        self.fetcher = fetcher
        self.github_token = os.getenv("GITHUB_TOKEN", "")

    def fetch(self, max_items: int = 15) -> List[dict]:
        all_results = []

        print("📡 抓取 GitHub Trending（本周 star 增速榜）...")
        trending = self._fetch_trending()
        all_results.extend(trending)
        print(f"  ✓ Trending 获取到 {len(trending)} 个项目")

        time.sleep(0.5)

        print("📡 搜索本周新创建的 AI 仓库...")
        new_repos = self._fetch_new_repos()
        all_results.extend(new_repos)
        print(f"  ✓ 新仓库搜索获取到 {len(new_repos)} 个项目")

        results = self._deduplicate(all_results)
        results.sort(key=lambda x: (x.get("weekly_stars", 0), x.get("stars", 0)), reverse=True)

        return results[:max_items]

    def _fetch_trending(self) -> List[dict]:
        """抓取 GitHub Trending 页面"""
        items = []

        for lang in TRENDING_LANGUAGES:
            try:
                url = f"https://github.com/trending/{lang}?since=weekly" if lang else \
                      "https://github.com/trending?since=weekly"
                resp = self.fetcher.get(url)
                soup = BeautifulSoup(resp.text, "lxml")

                articles = soup.select("article.Box-row")
                if not articles:
                    articles = soup.find_all("article")

                for repo in articles:
                    # --- 项目名 ---
                    name_el = repo.select_one("h2 a")
                    if not name_el:
                        continue
                    full_name = name_el.get("href", "").strip("/")
                    if not full_name or "/" not in full_name:
                        continue
                    # 清理空白和引号
                    full_name = re.sub(r'[\s"\']+', "", full_name.replace("\n", ""))

                    # --- 描述 ---
                    desc_el = repo.select_one("p.col-9")
                    description = desc_el.text.strip() if desc_el else ""

                    if not is_ai_related(full_name, description):
                        continue

                    # --- 本周星数 ---
                    weekly_stars = 0
                    ws_el = repo.select_one("span.d-inline-block.float-sm-right")
                    if ws_el:
                        weekly_stars = _parse_int(ws_el.text)

                    # --- 总星数 ---
                    total_stars = 0
                    for a in repo.select("a.Link--muted"):
                        text = a.text.strip()
                        if re.match(r"^[\d,]+$", text):
                            total_stars = _parse_int(text)
                            break

                    # --- 语言 ---
                    lang_el = repo.select_one("[itemprop='programmingLanguage']")
                    language = lang_el.text.strip() if lang_el else ""

                    items.append({
                        "name": full_name,
                        "url": f"https://github.com/{full_name}",
                        "description": description,
                        "weekly_stars": weekly_stars,
                        "stars": total_stars,
                        "language": language,
                        "source": "github_trending",
                    })

                time.sleep(1)

            except Exception as e:
                print(f"  ⚠ Trending/{lang or 'all'} 抓取失败: {e}")

        return items

    def _fetch_new_repos(self) -> List[dict]:
        """搜索本周新创建的 AI 仓库"""
        items = []
        since = (datetime.utcnow() - timedelta(days=7)).strftime("%Y-%m-%d")

        headers = {"Accept": "application/vnd.github.v3+json"}
        if self.github_token:
            headers["Authorization"] = f"token {self.github_token}"

        queries = [
            f"ai created:>={since}",
            f"llm created:>={since}",
            f"machine-learning created:>={since}",
        ]

        for q in queries:
            try:
                params = {"q": q, "sort": "stars", "order": "desc", "per_page": 10}
                data = self.fetcher.get_json(
                    "https://api.github.com/search/repositories",
                    params=params, headers=headers, use_cache=False,
                )
                for repo in data.get("items", []):
                    items.append({
                        "name": repo["full_name"],
                        "url": repo["html_url"],
                        "description": repo.get("description") or "",
                        "stars": repo.get("stargazers_count", 0),
                        "weekly_stars": 0,
                        "language": repo.get("language", ""),
                        "source": "github_search",
                        "created": repo.get("created_at", ""),
                    })
                time.sleep(0.5)
            except Exception as e:
                print(f"  ⚠ 搜索 '{q}' 失败: {e}")

        return items

    def _deduplicate(self, items: List[dict]) -> List[dict]:
        merged = {}
        for item in items:
            key = item["name"].lower()
            if key in merged:
                existing = merged[key]
                existing["weekly_stars"] = max(existing.get("weekly_stars", 0),
                                               item.get("weekly_stars", 0))
                existing["stars"] = max(existing.get("stars", 0),
                                        item.get("stars", 0))
                if item.get("description") and not existing.get("description"):
                    existing["description"] = item["description"]
                existing["source"] = "trending+search"
            else:
                merged[key] = item
        return list(merged.values())
