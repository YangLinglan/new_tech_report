"""
速率限制工具 — 请求间隔控制 + User-Agent 轮换 + 重试退避
"""
import time
import random
import functools
from typing import Callable

# User-Agent 池，模拟真实浏览器
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:127.0) Gecko/20100101 Firefox/127.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14.5; rv:127.0) Gecko/20100101 Firefox/127.0",
]


def random_ua() -> str:
    """随机返回一个 User-Agent"""
    return random.choice(USER_AGENTS)


class RateLimiter:
    """请求速率限制器"""

    def __init__(self, min_interval: float = 2.5, max_retries: int = 3, backoff_base: float = 2.0):
        self.min_interval = min_interval
        self.max_retries = max_retries
        self.backoff_base = backoff_base
        self._last_request_time = 0.0

    def wait(self):
        """等待直到满足最小间隔"""
        now = time.time()
        elapsed = now - self._last_request_time
        if elapsed < self.min_interval:
            sleep_time = self.min_interval - elapsed + random.uniform(0, 0.5)
            time.sleep(sleep_time)
        self._last_request_time = time.time()

    def retry(self, func: Callable, *args, **kwargs):
        """带退避重试的请求执行"""
        last_exception = None
        for attempt in range(self.max_retries):
            try:
                self.wait()
                return func(*args, **kwargs)
            except Exception as e:
                last_exception = e
                if attempt < self.max_retries - 1:
                    wait_time = self.backoff_base ** (attempt + 1) + random.uniform(0, 1)
                    print(f"  ⚠ 请求失败（{e}），{wait_time:.1f}秒后重试 ({attempt + 2}/{self.max_retries})")
                    time.sleep(wait_time)
        raise last_exception
