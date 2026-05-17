---
name: blog-knowledge-scanner
version: 1.0
description: 博主知识扫描器 — 定期扫描S+A级AI技术博主的新博文，提取可优化Hermes/Claude Code的知识点
trigger: 当需要扫描博主新博文，或手动运行知识提取时
---

# 博主知识扫描器

## 功能
定期扫描S+A级AI技术博主的新博文，提取可优化Hermes和Claude Code系统的知识点。

## S级博主（必扫）— RSS博客
| 博主 | URL | 核心关注 |
|------|-----|----------|
| noonafter | https://noonafter.cn/ | Claude Code逆向、Hook踩坑、MCP封装 |
| Sankalp | https://sankalp.bearblog.dev/ | Agent类型、工作流工程化 |
| Anthropic Engineering | https://www.anthropic.com/engineering/ | 官方权威：上下文工程 |

## A级博主（选扫）— RSS博客
| 博主 | URL | 核心关注 |
|------|-----|----------|
| Thomas Landgraf | https://medium.com/@tl_99311 | Context Engineering、知识文件 |
| Cole Medin | https://colemedin.com/ | AI Agent架构 |
| Nate Herk | https://nateherk.com/ | Claude Code实践 |

## YouTube频道监控 ✅ 已实现
**状态**：2026-05-11 已完成开发

**脚本**：`/home/simon/.hermes/blog-scanner/youtube_monitor.py`

**S级频道（2个）**：
| 博主 | Channel ID | 核心关注 |
|------|------------|----------|
| Andrej Karpathy | UCPk8m_r6fkUSYmvgCBwq-sw | LLM架构、神经网络、NLP |
| Cole Medin | UCMwVTLZIRRUyyVrkjDpn4pA | AI Agent架构、MCP实践 |

**A级频道（7个）**：
| 博主 | Channel ID | 核心关注 |
|------|------------|----------|
| Corbin Brown | UCJFMlSxcvlZg5yZUYJT0Pug | AI编程工具（Cursor、Claude Code） |
| AI Luke | UCoaAe6ighxrzJuHeFPAlCeA | Claude Code实操 |
| Nate Herk | UC2ojq-nuP8ceeHqiroeKhBA | AI自动化、n8n工作流 |
| Sabrina Ramonov | UCiGWNa6QK6CiKPvv5-YPv8g | AI prompts、Agent系统 |
| Matt Wolfe | UChpleBmo18P08aKCIgti38g | AI工具评测、新闻 |
| GosuCoder | UCQd9wpBDkfQxqxGIBko2fKg | AI编程工具对比 |
| Mark Kashef | UCHkzp52CldSPZqU5T49mOnA | AI Agent、多步提示 |

**运行**：
```bash
python3 /home/simon/.hermes/blog-scanner/youtube_monitor.py
```

**输出文件**：
- `/home/simon/.hermes/blog-scanner/new_videos.json` — 新视频列表
- `/home/simon/.hermes/blog-scanner/youtube_last_scan.json` — 上次扫描状态
- `/home/simon/.hermes/blog-scanner/youtube_weekly_prompt.txt` — 知识提取prompt

## 使用方法

### 手动扫描
```bash
python3 /home/simon/.hermes/blog-scanner/scan.py
```

### 查看扫描结果
- 新博文列表：`/home/simon/.hermes/blog-scanner/new_posts.json`
- 上次扫描状态：`/home/simon/.hermes/blog-scanner/last_scan.json`
- 每周prompt：`/home/simon/.hermes/blog-scanner/weekly_prompt.txt`

### 更新博主名单
编辑 `/home/simon/.hermes/blog-scanner/blogger_list.json`，添加新博主：
```json
{
  "S": [...],
  "A": [
    ...,
    {
      "name": "新博主名",
      "url": "https://example.com/blog/",
      "tags": ["claude-code", "agents"],
      "focus": "关注方向"
    }
  ]
}
```

### 自动扫描（Cronjob）
- 已配置：每周一9:00自动运行
- 推送到：Telegram
- Job ID：049a195f6903

## 已提取的优化（不要重复建议）
1. Hook字段名修复（updatedInput/permissionDecision）
2. Hook链式覆盖→unified-bash-guard.sh
3. 鲁班MCP输出清洗（_cleanup_output）
4. Agent类型路由（agent-type-routing skill）
5. /handoff跨session续接
6. Compaction后知识重载
7. Tool schema required字段
8. Context rot管理（context-rot-guard skill）

## 重点关注方向
- Claude Code Hook开发（字段名、链式覆盖）
- MCP封装实践（输出清洗、Tools>Resources）
- Agent类型分类（Explore/Plan/general）
- 上下文工程（最小高信号token、Compaction策略）
- 知识文件管理（创建工作流、大小管理、演进模式）

## 约束
- 不需要微信集成
- 不引入新LLM provider
- 核心目标：抖店电商运营自动化