"""
翻译工具 — 使用 Google Translate 将英文内容翻译为中文
"""
import os
import time
from typing import List


# 尝试使用 deep-translator（免费 Google Translate）
def _get_translator():
    """获取翻译器实例"""
    try:
        from deep_translator import GoogleTranslator
        proxies = {}
        http_proxy = os.getenv("HTTP_PROXY", "")
        https_proxy = os.getenv("HTTPS_PROXY", "")
        if http_proxy:
            proxies["http"] = http_proxy
        if https_proxy:
            proxies["https"] = https_proxy

        translator = GoogleTranslator(source="en", target="zh-CN", proxies=proxies or None)
        return translator
    except ImportError:
        return None


def translate_text(text: str) -> str:
    """翻译单段文本"""
    if not text or not text.strip():
        return text

    # 纯英文才翻译，已经是中文的跳过
    has_chinese = any('一' <= c <= '鿿' for c in text)
    if has_chinese:
        return text

    translator = _get_translator()
    if translator is None:
        return text  # 无翻译器，返回原文

    try:
        result = translator.translate(text)
        time.sleep(0.3)  # 避免被限速
        return result
    except Exception as e:
        print(f"    ⚠ 翻译失败: {e}")
        return text


def translate_batch(texts: List[str]) -> List[str]:
    """批量翻译（逐个翻译但合并结果）"""
    results = []
    total = len(texts)
    for i, text in enumerate(texts):
        if text.strip():
            translated = translate_text(text)
            results.append(translated)
        else:
            results.append(text)
        if total > 1 and (i + 1) % 5 == 0:
            print(f"    📝 翻译进度: {i+1}/{total}")
            time.sleep(0.5)  # 每 5 条多休息一下
    return results


def translate_github_projects(projects: List[dict]) -> List[dict]:
    """翻译 GitHub 项目列表的描述"""
    if not projects:
        return projects

    print("  🌐 翻译 GitHub 项目描述...")
    descriptions = [p.get("description", "") for p in projects]
    translated = translate_batch(descriptions)

    for i, proj in enumerate(projects):
        if translated[i]:
            proj["description_cn"] = translated[i]
        else:
            proj["description_cn"] = proj.get("description", "")
    return projects


def translate_news_items(news: List[dict]) -> List[dict]:
    """翻译新闻列表的标题"""
    if not news:
        return news

    print("  🌐 翻译新闻标题...")
    titles = [n.get("title", "") for n in news]
    translated = translate_batch(titles)

    for i, item in enumerate(news):
        if translated[i]:
            item["title_cn"] = translated[i]
        else:
            item["title_cn"] = item.get("title", "")
    return news
