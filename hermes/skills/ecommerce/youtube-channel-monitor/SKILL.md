---
name: youtube-channel-monitor
version: 1.0
description: YouTube频道RSS监控 — 定期扫描S+A级AI博主YouTube频道的新视频，对接blog-knowledge-scanner知识提取系统
trigger: 当需要监控YouTube博主频道、扫描AI技术博主新视频时
---

# YouTube频道监控

## 功能
通过YouTube RSS feed监控S+A级AI博主YouTube频道的新视频，对接知识提取系统。

## 频道列表

### S级频道（2个）
| 博主 | Channel ID | 核心关注 |
|------|------------|----------|
| Andrej Karpathy | UCPk8m_r6fkUSYmvgCBwq-sw | LLM架构、神经网络、NLP |
| Cole Medin | UCMwVTLZIRRUyyVrkjDpn4pA | AI Agent架构、MCP实践 |

### A级频道（7个）
| 博主 | Channel ID | 核心关注 |
|------|------------|----------|
| Corbin Brown | UCJFMlSxcvlZg5yZUYJT0Pug | AI编程工具（Cursor、Claude Code） |
| AI Luke | UCoaAe6ighxrzJuHeFPAlCeA | Claude Code实操 |
| Nate Herk | UC2ojq-nuP8ceeHqiroeKhBA | AI自动化、n8n工作流 |
| Sabrina Ramonov | UCiGWNa6QK6CiKPvv5-YPv8g | AI prompts、Agent系统 |
| Matt Wolfe | UChpleBmo18P08aKCIgti38g | AI工具评测、新闻 |
| GosuCoder | UCQd9wpBDkfQxqxGIBko2fKg | AI编程工具对比 |
| Mark Kashef | UCHkzp52CldSPZqU5T49mOnA | AI Agent、多步提示 |

## 脚本
`/home/simon/.hermes/blog-scanner/youtube_monitor.py`

## 运行
```bash
python3 /home/simon/.hermes/blog-scanner/youtube_monitor.py
```

## 输出文件
- `/home/simon/.hermes/blog-scanner/new_videos.json` — 新视频列表
- `/home/simon/.hermes/blog-scanner/youtube_last_scan.json` — 上次扫描状态
- `/home/simon/.hermes/blog-scanner/youtube_notification.md` — 通知报告存档
- `/home/simon/.hermes/blog-scanner/youtube_weekly_prompt.txt` — 知识提取prompt

## 技术细节
- YouTube RSS Feed: `https://www.youtube.com/feeds/videos.xml?channel_id={ID}`
- 解析方式: regex（避免XML namespace问题，ElementTree无法解析`yt:`命名空间）
- 代理: 使用系统HTTPS_PROXY环境变量（Linux-1有公网代理，YouTube需要翻墙）
- 首次扫描=基线：所有视频记入youtube_last_scan.json，new_videos.json为空
- 后续扫描：对比基线，只输出新增视频

## 通知机制

### Cronjob配置
- Job ID: ca585e0931fe
- Schedule: 每周一9:00
- Deliver: `telegram:7332222729`（必须带chat_id，否则报"no delivery target resolved"）
- 重复: 999次

### 通知策略
| 场景 | 通知方式 | 内容 |
|------|---------|------|
| 有新视频 | Telegram推送 | 频道名+视频标题+链接+重点提示 |
| 无新视频 | 静默不推 | 不打扰主人 |
| 扫描失败 | Telegram推送 | 错误信息 |

### 通知格式
```
🔔 YouTube博主周报 — [日期]
发现 N 个新视频

🎬 S级频道
• [频道名]: [视频标题]
  [url]

📺 A级频道
• [频道名]: [视频标题]
  [url]

💡 重点：Claude Code技巧、Hook开发、MCP封装、Agent工作流
```

### Telegram Bot信息
- Bot: @Simon_sun_Hermes_bot
- 主人chat_id: 7332222729
- 群组chat_id: -5142449168（群组推送失败，用私聊）

## 添加新频道
1. 获取频道ID: 访问频道页面，从URL或页面源码提取channel_id
2. 编辑 `/home/simon/.hermes/blog-scanner/youtube_channels.json`
3. 格式: `{"S": [...], "A": [...]}`
