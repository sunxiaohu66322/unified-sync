---
name: session-archive
description: Telegram端对话存档——生成对话总结+保存标题+刷新skills+输出接续提示，让新会话能接续任务。触发词：对话存档、存档、保存对话、session-archive、/save。
version: 2.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [session, archive, save, title, telegram, handoff]
    related_skills: [task-closure-guard]
---

# Session Archive — 对话存档技能 v2

## 核心场景

在 Telegram 中无法输入 EXIT 命令。当对话快结束时，用户说"对话存档"，本技能自动：
1. **生成对话总结** — 归纳本次对话做了什么、关键决策、待办事项
2. **保存会话标题** — 写入 state.db，方便后续搜索和 /resume
3. **刷新 Skills** — 让其他对话新产生的技能全局可用
4. **输出接续提示** — 一段可复制粘贴的文本，在新会话中输入即可接续

## 触发条件

用户发送以下任意内容时加载本技能：
- "对话存档"
- "存档"
- "保存对话"
- "session-archive"
- "/save"
- "继续"（当上下文显示本会话已完成上一任务、用户期望接续时，加载此技能并生成存档）

## 存档流程

### 步骤 1：生成对话总结

**不要调用 generate_exit_title()** — 那个只生成3-7词短标题，不适合做总结。

直接由 Hermes 主脑根据当前对话上下文生成结构化总结，格式：

```
## 对话存档 — {主题}

**Session ID**: {当前session_id}
**时间**: {当前时间}

### 完成事项
- {列出本次对话已完成的关键任务}

### 关键决策
- {列出做出的重要决策和原因}

### 待办/未完成
- {列出还没做完的事}

### 关键文件/路径
- {列出本次涉及的重要文件路径}

### 上下文要点
- {新会话接续时必须知道的背景信息}
```

如果对话很短（<3轮），简化为只记录主题。

### 步骤 2：保存会话标题到数据库

```python
import sqlite3, time
from pathlib import Path

db_path = Path.home() / ".hermes" / "state.db"
session_id = "{当前session_id}"
title = "{步骤1生成的主题，3-7词}"

conn = sqlite3.connect(db_path)
cur = conn.execute("SELECT title FROM sessions WHERE id = ?", (session_id,))
row = cur.fetchone()
existing_title = row[0] if row else None

if not existing_title or existing_title.startswith("关于:"):
    title_with_sid = f"{title} {session_id}"
    conn.execute(
        "UPDATE sessions SET title = ?, ended_at = ? WHERE id = ?",
        (title_with_sid, time.time(), session_id)
    )
    conn.commit()
conn.close()
```

**⚠️ 数据库Schema注意**：`sessions`表没有`updated_at`列！排序必须用`started_at`。

### 步骤 3：刷新 Skills

```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path.home() / ".hermes" / "hermes-agent"))
from agent.skill_commands import reload_skills
result = reload_skills()
```

### 步骤 4：输出存档结果 + 接续提示

向用户返回：

```
📦 对话存档完成

Session: {session_id}
标题: {title}

📋 对话总结:
{步骤1的完整总结}

---
💡 接续方式：在新对话中发送以下内容即可接续任务：

[接续] {title}
上下文：{3-5句关键背景}
待办：{未完成事项列表}
```

**关键**：接续提示要简洁但信息完整，让新会话的 Hermes 能理解上下文并继续工作。

## 重要约束

1. **总结由 Hermes 主脑直接生成** — 不调用外部函数，基于当前对话上下文归纳
2. **session_id 从系统上下文获取** — 不猜测，不硬编码
3. **标题要简短** — 3-7词，不含总结内容
4. **接续提示要可复制粘贴** — 用户直接复制到新对话即可
5. **不触发 /new** — 存档后对话继续存在，用户可以继续聊或手动 /new
6. **如果对话很短（<3轮）** — 简化总结，只记录主题
7. **sessions表没有updated_at列** — 排序和查询必须用`started_at`
8. **messages表结构**：`id, session_id, role, content, tool_call_id, tool_calls, tool_name, timestamp, token_count, finish_reason, reasoning, ...` — 查对话内容用这个表

## 与 /new 的区别

| | /new 命令 | 对话存档技能 |
|---|---|---|
| 触发方式 | 发 /new | 说"对话存档" |
| 生成总结 | ❌ 只生成短标题 | ✅ 完整结构化总结 |
| 保存标题 | ✅ | ✅ |
| 刷新skills | ❌ | ✅ reload_skills |
| 输出接续提示 | ❌ | ✅ 可复制粘贴 |
| 会话结束 | ✅ 重置 | ❌ 不退出 |
| Phoenix记忆 | ✅ on_session_finalize | ❌ 需手动/new触发 |

## 注意

- 存档后如果要让 Phoenix 记忆系统保存本次对话，仍需手动发 `/new` 开启新会话
- 存档 ≠ 退出，对话仍然可以继续
- 接续提示是给"人"复制粘贴用的，不是系统自动注入的