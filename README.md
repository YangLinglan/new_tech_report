# 🤖 AI 周报助手

每周自动抓取 AI 领域的新技术、新项目，生成精美报告并发送到你的邮箱。

## 功能

- 🔥 **GitHub 热门 AI 项目** — 抓取本周 star 飙升的 AI/ML 仓库
- 📰 **AI 新闻速览** — 聚合 Hacker News、Reddit r/MachineLearning 热帖
- 📧 **自动邮件推送** — 生成 HTML 报告，通过 Outlook 发送
- ⏱️ **定时执行** — 守护进程模式，每周一自动运行
- 🛡️ **速率保护** — 内置 UA 轮换、请求冷却、重试退避

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置私人信息

```bash
cp .env.example .env
```

编辑 `.env` 文件，填写你的邮箱和代理信息：

```ini
EMAIL_SENDER=your_email@outlook.com
EMAIL_PASSWORD=your_app_password       # Outlook 应用密码
EMAIL_RECEIVER=your_email@outlook.com

# GitHub Token（可选，提升 API 限额）
GITHUB_TOKEN=

# HTTP 代理（可选）
HTTP_PROXY=http://127.0.0.1:7890
HTTPS_PROXY=http://127.0.0.1:7890
```

> **Outlook 应用密码获取方式：**
> 登录 https://account.microsoft.com/security → 安全 → 高级安全选项 → 应用密码 → 创建新的应用密码

### 3. 测试邮箱

```bash
python main.py --test
```

### 4. 手动发送一次

```bash
python main.py --once
```

### 5. 守护进程（每周一自动发送）

```bash
python main.py --daemon
```

## 命令参数

| 参数 | 简写 | 说明 |
|------|------|------|
| `--once` | `-o` | 手动运行一次完整流程 |
| `--week` | `-w` | 同 `--once` |
| `--test` | `-t` | 测试邮箱配置 |
| `--daemon` | `-d` | 守护进程模式 |

## 配置文件

`config.yaml` 控制抓取行为（无需修改，默认即可用）：

- `keywords` — 搜索关键词
- `lookback_days` — 回溯天数
- `report.max_github_projects` — 每期最多 GitHub 项目数
- `report.max_news_items` — 每期最多新闻条数
- `rate_limit.min_interval` — 请求最小间隔（秒）

## 项目结构

```
new_tech_report/
├── main.py                  # 主入口
├── config.yaml              # 公开配置
├── .env                     # 私人配置（需自己创建，已 gitignore）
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
    └── rate_limiter.py      # 速率限制
```

## 部署建议

### Windows（任务计划程序）

1. 创建 `.bat` 批处理文件：
   ```batch
   cd /d D:\AAstudy\new_tech_report
   python main.py --once
   ```
2. 在"任务计划程序"中创建每周一 9:00 执行的任务

### Linux / Mac（cron）

```bash
crontab -e
# 添加：每周一 9:00 执行
0 9 * * 1 cd /path/to/new_tech_report && python main.py --once
```
