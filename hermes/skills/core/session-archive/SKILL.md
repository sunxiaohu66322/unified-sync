---
name: session-archive
description: 当用户在 Telegram/其他平台说"保存对话"或"存档"时，用于将当前对话起标题并存档，同时刷新所有 skills 让新技能全局可用。触发词：保存、存档、session-archive、结束并保存。
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [session, archive, save, title, telegram]
    related_skills: [task-template]
---

# Session Archive — 对话存档技能

## 触发条件

用户在 Telegram（或其他 messaging 平台）发送以下任意内容时，加载本技能：

- "保存"
- "存档"
- "保存对话"
- "session-archive"
- "结束并保存"
- "/save"

## 存档流程

执行以下步骤，全部成功才算完成：

### 步骤 1：确定会话 ID

当前平台的会话 ID 存储在 SQLite 数据库中：

```python
import sqlite3
from pathlib import Path

db_path = Path.home() / ".hermes" / "state.db"
conn = sqlite3.connect(db_path)
cur = conn.execute(
    "SELECT id, title, source, updated_at FROM sessions "
    "WHERE source = ? AND title IS NULL "
    "ORDER BY updated_at DESC LIMIT 1",
    ("telegram",)
)
row = cur.fetchone()
conn.close()

if row:
    session_id = row[0]  # e.g. "20260512_025756_abc123"
    print(f"当前会话ID: {session_id}")
else:
    # 如果所有会话都有标题了，找最新的一个
    conn = sqlite3.connect(db_path)
    cur = conn.execute(
        "SELECT id FROM sessions ORDER BY updated_at DESC LIMIT 1"
    )
    row = cur.fetchone()
    conn.close()
    session_id = row[0] if row else None
```

### 步骤 2：生成会话标题

使用 `generate_exit_title()` 为当前对话生成归纳性标题：

```python
import sys
sys.path.insert(0, str(Path.home() / ".hermes" / "hermes-agent"))

# 先获取对话历史（从 sessions.db 读取）
from hermes_state import SessionDB
db = SessionDB()
messages = db.get_session_messages(session_id) if hasattr(db, 'get_session_messages') else []

# 生成标题
from agent.title_generator import generate_exit_title
exit_title = generate_exit_title(
    conversation_history=messages[-20:] if messages else [],
    session_id=session_id,
    timeout=20.0,
    main_runtime={
        "model": "astron-code-latest",
        "provider": "xfyun",
    }
)
print(f"生成标题: {exit_title}")
```

如果 `generate_exit_title` 失败或返回空，用以下规则回退：

```python
# 回退：取对话前3条消息的关键词
if not exit_title:
    user_msgs = [m.get("content","") for m in messages if m.get("role") == "user"]
    if user_msgs:
        first_topic = user_msgs[0][:30]
        exit_title = f"关于: {first_topic}"
```

### 步骤 3：保存会话标题到数据库

```python
import sqlite3
from pathlib import Path

db_path = Path.home() / ".hermes" / "state.db"
conn = sqlite3.connect(db_path)

# 标题格式：任务名 + 会话ID（方便 /resume 搜索）
title_with_sid = f"{exit_title} {session_id}" if session_id else exit_title

conn.execute(
    "UPDATE sessions SET title = ?, ended_at = ? WHERE id = ?",
    (title_with_sid, __import__('time').time(), session_id)
)
conn.commit()
conn.close()
print(f"✅ 标题已保存: {title_with_sid}")
```

### 步骤 4：重新加载所有 Skills

```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path.home() / ".hermes" / "hermes-agent"))

from agent.skill_commands import reload_skills

result = reload_skills()
print(f"✅ Skills 已刷新:")
print(f"   总计: {result['total']} 个 skills")
print(f"   新增: {[s['name'] for s in result['added']]}")
print(f"   移除: {[s['name'] for s in result['removed']]}")
```

### 步骤 5：确认存档完成

向用户返回存档结果，格式：

```
📦 对话存档完成

Session ID: {session_id}
标题: {exit_title}
Skills 已刷新: {total} 个
新增: {added列表或"无"}
```

## 重要约束

1. **不需要用户输入标题** — 全部自动生成，除非用户主动指定了标题词
2. **会话 ID 来自数据库查询** — 不要假设 task_id 或猜测 session_id
3. **reload_skills() 只刷新 slash 命令映射** — 新技能内容在下一次 `/skill-name` 调用时才加载到系统提示，这是预期行为
4. **所有步骤必须全部成功** — 任何一步失败都要汇报错误

## 验证步骤

- [ ] 查询 `state.db` 确认会话已有标题
- [ ] 运行 `hermes skills list | wc -l` 确认 skills 数量
- [ ] 新会话中 `/skill session-archive` 能正常加载本技能
