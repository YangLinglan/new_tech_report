# 🤖 AI 周报助手

抓取过去一周 AI 领域的新技术、新项目，自动翻译为中文，生成精美报告并发送到你的邮箱。

## 功能

- 🔥 **GitHub 热门 AI 项目** — 抓取本周 star 飙升 + 新创建的 AI/ML 仓库
- 📰 **AI 新闻速览** — 聚合 Hacker News 高分 AI 文章，自动翻译为中文
- 🌐 **自动翻译** — 所有英文标题和描述通过 Google Translate 翻译为中文
- 📧 **邮件推送** — 生成 HTML 报告，自动发送到邮箱
- 🛡️ **速率保护** — 内置 UA 轮换、请求冷却、重试退避、本地缓存

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置邮箱

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```ini
# Gmail 邮箱
EMAIL_SENDER=your_email@gmail.com
EMAIL_PASSWORD=你的16位应用专用密码
EMAIL_RECEIVER=your_email@gmail.com

# HTTP 代理（可选，国内访问 Google 需要）
HTTP_PROXY=http://127.0.0.1:7890
HTTPS_PROXY=http://127.0.0.1:7890
```

> **Gmail 应用专用密码获取：**
> 1. 打开 https://myaccount.google.com/security
> 2. 开启「两步验证」
> 3. 访问 https://myaccount.google.com/apppasswords
> 4. 输入应用名称（如 `AI 周报`）→ 创建
> 5. 复制 16 位密码（不含空格）填入 `.env`

### 3. 测试邮箱

```bash
python main.py --test
```

### 4. 运行周报

```bash
python main.py              # 默认抓取最近 7 天
python main.py --days 14    # 抓取最近 14 天
```

## 命令参数

| 参数 | 简写 | 说明 |
|------|------|------|
| `--test` | `-t` | 测试邮箱配置 |
| `--days N` | `-d N` | 回溯 N 天（默认 7 天） |

## 配置文件 (`config.yaml`)

可自定义抓取行为（默认即可用）：

- `keywords` — 搜索关键词
- `lookback_days` — 回溯天数（默认 7）
- `report.max_github_projects` — 每期最多 GitHub 项目数
- `report.max_news_items` — 每期最多新闻条数
- `rate_limit.min_interval` — 请求最小间隔（秒），建议 ≥ 2 秒

## 项目结构

```
new_tech_report/
├── main.py                  # 主入口
├── config.yaml              # 公开配置
├── .env                     # 私人配置（自己创建，已 gitignore）
├── .env.example             # .env 模板
├── requirements.txt         # 依赖
├── fetchers/
│   ├── base.py              # 基础抓取器（缓存/UA/代理）
│   ├── github_trending.py   # GitHub 热门项目
│   └── ai_news.py           # AI 新闻抓取
├── formatter/
│   └── report.py            # HTML 报告生成
├── sender/
│   └── email_sender.py      # 邮件发送
└── utils/
    ├── rate_limiter.py      # 速率限制
    └── translator.py        # 翻译工具
```
