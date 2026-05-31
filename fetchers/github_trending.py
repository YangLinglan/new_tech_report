"""
GitHub 热门 AI 项目抓取
- GitHub Trending 页面解析（本周最热）
- GitHub Search API 补充（AI/ML 关键词仓库）
"""
import re
import os
from datetime import datetime, timedelta
from typing import List
from bs4 import BeautifulSoup
from fetchers.base import BaseFetcher


# AI/ML 相关的关键词过滤（用于 Trending 页面筛选）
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

# AI 编程语言（Trending 页面按语言筛选时关注这些）
AI_LANGUAGES = ["python", "jupyter-notebook", "rust", "typescript", "go"]


def is_ai_related(name: str, description: str) -> bool:
    """判断项目是否与 AI 相关"""
    text = f"{name} {description}".lower()
    return any(kw in text for kw in AI_KEYWORDS)


class GitHubTrendingFetcher:
    """抓取 GitHub 上 AI 相关热门项目"""

    def __init__(self, fetcher: BaseFetcher):
        self.fetcher = fetcher
        self.github_token = os.getenv("GITHUB_TOKEN", "")

    def fetch(self, max_items: int = 15) -> List[dict]:
        """抓取本周 AI 热门项目，合并 Trending + Search 结果"""
        results = []

        # 方法 1：GitHub Trending 页面
        print("📡 抓取 GitHub Trending 页面...")
        trending = self._fetch_trending_page()
        results.extend(trending)
        print(f"  ✓ Trending 页面获取到 {len(trending)} 个 AI 项目")

        # 间隔一下，避免触发限制
        import time
        time.sleep(0.5)

        # 方法 2：GitHub Search API
        print("📡 搜索 GitHub 仓库 API...")
        search = self._fetch_search_api()
        results.extend(search)
        print(f"  ✓ 搜索 API 获取到 {len(search)} 个 AI 项目")

        # 去重 + 排序 + 截取
        results = self._deduplicate(results)
        results.sort(key=lambda x: x.get("stars", 0), reverse=True)
        return results[:max_items]

    def _fetch_trending_page(self) -> List[dict]:
        """从 GitHub Trending 页面抓取"""
        items = []
        languages_to_check = AI_LANGUAGES

        for lang in languages_to_check:
            try:
                url = f"https://github.com/trending/{lang}?since=weekly"
                resp = self.fetcher.get(url)
                soup = BeautifulSoup(resp.text, "lxml")

                repos = soup.find_all("article", class_="Box-row")
                for repo in repos:
                    h2 = repo.find("h2", class_="h3")
                    if not h2:
                        continue
                    name_link = h2.find("a")
                    if not name_link:
                        continue
                    full_name = name_link.get("href", "").strip("/")

                    desc_tag = repo.find("p", class_="col-9")
                    description = desc_tag.text.strip() if desc_tag else ""

                    # 只收集 AI 相关的
                    if not is_ai_related(full_name, description):
                        continue

                    # 星数
                    stars_tag = repo.find("span", class_="d-inline-block float-sm-right")
                    stars_text = stars_tag.text.strip() if stars_tag else "0"
                    stars = self._parse_stars(stars_text)

                    # 语言
                    lang_tag = repo.find("span", itemprop="programmingLanguage")
                    language = lang_tag.text.strip() if lang_tag else ""

                    items.append({
                        "name": full_name,
                        "url": f"https://github.com/{full_name}",
                        "description": description,
                        "stars": stars,
                        "language": language,
                        "source": "github_trending",
                    })
            except Exception as e:
                print(f"  ⚠ Trending/{lang} 抓取失败: {e}")

        return items

    def _fetch_search_api(self) -> List[dict]:
        """从 GitHub Search API 搜索近一周的 AI 仓库"""
        items = []
        since = (datetime.utcnow() - timedelta(days=7)).strftime("%Y-%m-%d")

        headers = {"Accept": "application/vnd.github.v3+json"}
        if self.github_token:
            headers["Authorization"] = f"token {self.github_token}"

        # 按星数排序搜索
        params = {
            "q": f"ai OR machine-learning OR llm OR deep-learning created:>={since}",
            "sort": "stars",
            "order": "desc",
            "per_page": 30,
        }

        try:
            data = self.fetcher.get_json(
                "https://api.github.com/search/repositories",
                params=params,
                headers=headers,
                use_cache=False  # 搜索 API 结果不缓存，每次获取最新
            )
            for repo in data.get("items", []):
                items.append({
                    "name": repo["full_name"],
                    "url": repo["html_url"],
                    "description": repo.get("description", ""),
                    "stars": repo.get("stargazers_count", 0),
                    "language": repo.get("language", ""),
                    "source": "github_search",
                })
        except Exception as e:
            print(f"  ⚠ 搜索 API 失败: {e}")

        return items

    def _parse_stars(self, text: str) -> int:
        """解析星数字符串，如 '1,234 stars this week' -> 1234"""
        text = text.replace(",", "")
        match = re.search(r"(\d+)", text)
        return int(match.group(1)) if match else 0

    def _deduplicate(self, items: List[dict]) -> List[dict]:
        """按项目名去重，保留信息更完整的条目"""
        seen = {}
        for item in items:
            name = item["name"].lower()
            if name in seen:
                # 保留有描述的
                if item.get("description") and not seen[name].get("description"):
                    seen[name] = item
            else:
                seen[name] = item
        return list(seen.values())
