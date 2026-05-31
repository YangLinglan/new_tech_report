"""
基础抓取器 — 提供 HTTP 会话管理、缓存、通用抓取方法
"""
import os
import json
import hashlib
import requests
import time
from pathlib import Path
from utils.rate_limiter import RateLimiter, random_ua

CACHE_DIR = Path(__file__).parent.parent / ".cache"


class BaseFetcher:
    """抓取器基类，封装通用 HTTP 请求、缓存、错误处理"""

    def __init__(self, rate_limiter: RateLimiter, cache_ttl: int = 86400):
        self.limiter = rate_limiter
        self.cache_ttl = cache_ttl  # 默认缓存 24 小时
        self.session = self._build_session()
        CACHE_DIR.mkdir(exist_ok=True)

    def _build_session(self) -> requests.Session:
        s = requests.Session()
        s.headers.update({
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        })

        # 代理配置
        http_proxy = os.getenv("HTTP_PROXY")
        https_proxy = os.getenv("HTTPS_PROXY")
        if http_proxy or https_proxy:
            s.proxies = {}
            if http_proxy:
                s.proxies["http"] = http_proxy
            if https_proxy:
                s.proxies["https"] = https_proxy
        return s

    def get(self, url: str, params: dict = None, headers: dict = None, use_cache: bool = True) -> requests.Response:
        """带速率限制和重试的 GET 请求"""
        cache_key = self._cache_key(url, params)
        if use_cache:
            cached = self._cache_get(cache_key)
            if cached is not None:
                return cached

        def do_request():
            req_headers = {"User-Agent": random_ua()}
            if headers:
                req_headers.update(headers)
            resp = self.session.get(url, params=params, headers=req_headers, timeout=30)
            resp.raise_for_status()
            return resp

        resp = self.limiter.retry(do_request)

        if use_cache:
            self._cache_set(cache_key, resp)
        return resp

    def get_json(self, url: str, params: dict = None, headers: dict = None, use_cache: bool = True) -> dict | list:
        """GET 并解析为 JSON"""
        resp = self.get(url, params=params, headers=headers, use_cache=use_cache)
        return resp.json()

    def _cache_key(self, url: str, params: dict = None) -> str:
        raw = url + json.dumps(params or {}, sort_keys=True)
        return hashlib.md5(raw.encode()).hexdigest()

    def _cache_get(self, key: str) -> requests.Response | None:
        cache_file = CACHE_DIR / f"{key}.json"
        if not cache_file.exists():
            return None
        try:
            data = json.loads(cache_file.read_text(encoding="utf-8"))
            if time.time() - data["ts"] > self.cache_ttl:
                return None
            # 返回一个类似 Response 的对象
            resp = requests.Response()
            resp.status_code = 200
            resp._content = json.dumps(data["body"], ensure_ascii=False).encode("utf-8")
            resp.encoding = "utf-8"
            return resp
        except Exception:
            return None

    def _cache_set(self, key: str, resp: requests.Response):
        cache_file = CACHE_DIR / f"{key}.json"
        try:
            content_type = resp.headers.get("Content-Type", "")
            if "json" in content_type:
                body = resp.json()
            else:
                body = resp.text

            cache_file.write_text(
                json.dumps({"ts": time.time(), "body": body}, ensure_ascii=False),
                encoding="utf-8"
            )
        except Exception:
            pass  # 缓存写入失败不影响主流程
