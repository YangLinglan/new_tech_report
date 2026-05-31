"""
报告生成器 — 将抓取的数据整合为 HTML 邮件报告
"""
from datetime import datetime, date
from typing import List


# 支持的语言选择
FAVICON_MAP = {
    "Python": "🐍",
    "Jupyter Notebook": "📓",
    "TypeScript": "🟦",
    "JavaScript": "🟨",
    "Rust": "🦀",
    "Go": "🔵",
    "C++": "⚙️",
    "C": "⚙️",
    "Java": "☕",
    "Shell": "💻",
}


def _lang_icon(lang: str) -> str:
    return FAVICON_MAP.get(lang, "📦")


def build_report(github_projects: List[dict], news_items: List[dict]) -> str:
    """构建完整的 HTML 邮件报告"""
    now = datetime.now()
    week_start = now.strftime("%Y年%m月%d日")  # 简化处理

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AI 周报 — {week_start}</title>
</head>
<body style="margin:0;padding:0;background:#f5f5f5;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#f5f5f5;padding:20px 0;">
<tr><td align="center">
<table width="640" cellpadding="0" cellspacing="0" style="background:#fff;border-radius:8px;overflow:hidden;box-shadow:0 1px 3px rgba(0,0,0,.12);">
"""

    # ---- 头部 ----
    html += f"""
<tr>
  <td style="background:linear-gradient(135deg,#667eea,#764ba2);padding:30px 40px;text-align:center;">
    <h1 style="margin:0;color:#fff;font-size:26px;">🤖 AI 领域周报</h1>
    <p style="margin:8px 0 0;color:rgba(255,255,255,.85);font-size:14px;">
      {now.strftime("%Y年%m月%d日")} 发布 · 过去一周 AI 新技术与新项目
    </p>
  </td>
</tr>
"""

    # ---- GitHub 项目 ----
    html += _build_github_section(github_projects)

    # ---- 分隔 ----
    html += """
<tr><td style="padding:0 40px;"><hr style="border:none;border-top:1px solid #eee;margin:0;"></td></tr>
"""

    # ---- AI 新闻 ----
    html += _build_news_section(news_items)

    # ---- 尾部 ----
    html += f"""
<tr>
  <td style="padding:20px 40px;text-align:center;color:#999;font-size:12px;">
    本报告由 AI 周报助手自动生成 · 每周一推送<br>
    关键词：AI · Machine Learning · LLM · Generative AI<br>
    生成时间：{now.strftime("%Y-%m-%d %H:%M")}
  </td>
</tr>
"""
    html += """
</table>
</td></tr>
</table>
</body>
</html>"""
    return html


def _build_github_section(projects: List[dict]) -> str:
    """构建 GitHub 热门项目区块"""
    if not projects:
        return ""

    rows = ""
    for i, proj in enumerate(projects):
        stars = proj.get("stars", 0)
        weekly_stars = proj.get("weekly_stars", 0)
        lang = proj.get("language", "")
        icon = _lang_icon(lang)
        desc = proj.get("description_cn") or proj.get("description", "")
        if not desc:
            desc = "（该项目暂无描述）"

        # 星数标签：总星数 + 本周新增
        badges = ""
        if stars > 0:
            badges += f'<span style="background:#f0f0f0;color:#333;font-size:11px;padding:2px 8px;border-radius:10px;">⭐ {stars:,}</span> '
        if weekly_stars > 0:
            badges += f'<span style="background:#fff3cd;color:#856404;font-size:11px;padding:2px 8px;border-radius:10px;">📈 本周 +{weekly_stars:,}</span>'

        rows += f"""
<tr>
  <td style="padding:14px 0;border-bottom:{'none' if i == len(projects)-1 else '1px solid #f0f0f0'};">
    <a href="{proj['url']}" style="font-size:15px;font-weight:600;color:#1a73e8;text-decoration:none;">
      {icon} {proj['name']}
    </a>
    <span style="margin-left:6px;">{badges}</span>
    <br>
    <span style="color:#555;font-size:13px;">{desc}</span>
    <span style="color:#999;font-size:11px;margin-left:8px;">{lang}</span>
  </td>
</tr>"""

    return f"""
<tr>
  <td style="padding:30px 40px 20px;">
    <h2 style="margin:0;font-size:20px;color:#333;">🔥 GitHub 热门 AI 项目</h2>
    <p style="margin:4px 0 0;font-size:13px;color:#999;">本周 star 飙升的 AI/ML 仓库 Top {len(projects)}</p>
  </td>
</tr>
<tr>
  <td style="padding:0 40px 20px;">
    <table width="100%" cellpadding="0" cellspacing="0">
      {rows}
    </table>
  </td>
</tr>"""


def _build_news_section(news: List[dict]) -> str:
    """构建 AI 新闻区块"""
    if not news:
        return ""

    rows = ""
    for i, item in enumerate(news):
        score = item.get("score", 0)
        comments = item.get("comments", 0)
        source = item.get("source", "")
        date_str = item.get("date", "")

        meta_parts = []
        if score:
            meta_parts.append(f"👍 {score}")
        if comments:
            meta_parts.append(f"💬 {comments}")
        meta_parts.append(f"📅 {date_str}")
        meta = " · ".join(meta_parts)

        rows += f"""
<tr>
  <td style="padding:12px 0;border-bottom:{'none' if i == len(news)-1 else '1px solid #f0f0f0'};">
    <a href="{item['url']}" style="font-size:14px;font-weight:600;color:#1a73e8;text-decoration:none;">
      {item.get('title_cn', item['title'])}
    </a>
    <br>
    <span style="color:#999;font-size:12px;">[{source}] {meta}</span>
  </td>
</tr>"""

    return f"""
<tr>
  <td style="padding:30px 40px 20px;">
    <h2 style="margin:0;font-size:20px;color:#333;">📰 AI 新闻与讨论</h2>
    <p style="margin:4px 0 0;font-size:13px;color:#999;">来自 Hacker News、Reddit 的热门 AI 讨论</p>
  </td>
</tr>
<tr>
  <td style="padding:0 40px 30px;">
    <table width="100%" cellpadding="0" cellspacing="0">
      {rows}
    </table>
  </td>
</tr>"""
