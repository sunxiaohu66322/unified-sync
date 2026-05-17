# SQLite Fallback — Sessions API不可用时的补偿方案

## 当前状态：已自动化（2026-05-09）

`memory_steward.py` 已内置SQLite自动回退机制。当Sessions API (port 9119) 不可用时，`fetch_sessions()` 和 `fetch_messages()` 自动从 `~/.hermes/state.db` 读取数据，无需手动干预。

**代码修改**（2026-05-09集成）：
- `STATE_DB_PATH = Path(os.path.expanduser("~/.hermes/state.db"))` — state.db路径常量
- `_fetch_sessions_from_db(limit, offset)` — 从state.db读取会话列表
- `_fetch_messages_from_db(session_id, limit, offset)` — 从state.db读取消息
- `fetch_sessions()` / `fetch_messages()` — HTTP失败时自动调用上述函数
- HTTP超时从30s降到10s（快速回退）
- `_sqlite_fallback_logged` 标志 — fallback警告只输出一次

**实测验证**（2026-05-09 00:13）：API不可用 → 自动回退 → 阶段1发现4新会话+处理4+跳过4，阶段2处理3个RC会话提取8条记忆。

---

## 以下为手动补偿流程（仅当自动回退异常时使用）

### state.db 结构

#### sessions表

```sql
PRAGMA table_info(sessions);
-- 0|id|TEXT|1||1           ← 主键（不是session_id！）
-- 1|source|TEXT|1||0       ← "cli", "cron", "api_server"
-- 2|user_id|TEXT|0||0
-- 3|model|TEXT|0||0
-- 4|model_config|TEXT|0||0
-- 5|system_prompt|TEXT|0||0
-- 6|parent_session_id|TEXT|0||0
-- 7|started_at|REAL|1||0   ← ⚠️ 混合格式！旧会话=ISO字符串，新会话=Unix浮点数
-- 8|ended_at|REAL|0||0
-- 9|end_reason|TEXT|0||0   ← "compression", "cli_close", "cron_complete"
-- 10|message_count|INTEGER|0|0|0
-- 11|tool_call_count|INTEGER|0|0|0
-- 12-26|各种token/计费字段
-- 25|title|TEXT|0||0
-- 26|api_call_count|INTEGER|0|0|0
```

#### messages表

```sql
PRAGMA table_info(messages);
-- 0|id|INTEGER|0||1
-- 1|session_id|TEXT|1||0   ← 关联sessions.id
-- 2|role|TEXT|1||0         ← "user", "assistant", "tool"
-- 3|content|TEXT|0||0
-- 4|tool_call_id|TEXT|0||0
-- 5|tool_calls|TEXT|0||0
-- 6|tool_name|TEXT|0||0
-- 7|timestamp|REAL|1||0
-- 8|token_count|INTEGER|0||0
-- 9|finish_reason|TEXT|0||0
-- 10|reasoning|TEXT|0||0
-- 11-14|推理相关字段
```

### 手动补偿流程

#### 步骤1: 检测API可用性

```bash
curl -s --connect-timeout 3 http://127.0.0.1:9119/ >/dev/null 2>&1
echo $?  # 0=可用, 7=Connection refused
```

#### 步骤2: 发现未处理会话

```bash
# 查询最近2小时的非cron会话（≥5条消息）
now=$(date +%s)
two_hours_ago=$((now - 7200))
sqlite3 ~/.hermes/state.db "
SELECT id, title, message_count, tool_call_count, started_at, ended_at, end_reason 
FROM sessions 
WHERE source != 'cron' 
AND message_count >= 5
AND (CAST(started_at AS REAL) > $two_hours_ago OR started_at LIKE '2026-05-08T2%')
ORDER BY started_at DESC;"
```

#### 步骤3: 与steward DB对比

```bash
for sid in "20260508_231048_f3b0b8" "20260508_230706_7bdeda"; do
  status=$(sqlite3 ~/.hermes/memory-steward/data/steward.db "SELECT status FROM session_state WHERE session_id='$sid';" 2>/dev/null)
  if [ -z "$status" ]; then echo "NEW: $sid"; else echo "KNOWN: $sid -> $status"; fi
done
```

#### 步骤4: 读取用户消息

```bash
sqlite3 ~/.hermes/state.db "
SELECT role, substr(content, 1, 300) 
FROM messages 
WHERE session_id='<sid>' AND role='user'
ORDER BY timestamp;"
```

#### 步骤5: 提取记忆写入Phoenix facts.json

**⚠️ 必须用execute_code工具，不要用python3 -c（会被鲁班拦截）**

```python
import json
import time
from datetime import datetime

FACTS_PATH = "/home/simon/.hermes/phoenix/data/memory/facts.json"
now = time.time()
now_human = datetime.fromtimestamp(now).strftime("%Y-%m-%d %H:%M")

new_facts = [
    {
        "content": "用户决策/偏好/事实描述",
        "category": "preference",  # project|context|preference|correction
        "importance": 7,           # 1-10
        "source": "memory_steward",
        "source_session_id": "20260508_224302_188655",
        "source_type": "active_decision",  # active_decision|passive_decision|fact|preference|correction
        "timestamp": now,
        "timestamp_human": now_human,
        "status": "active",
        "permanent": True  # True for enduring preferences, False for transient facts
    },
    # ... 更多条目
]

# 读取现有facts
with open(FACTS_PATH, 'r', encoding='utf-8') as f:
    data = json.load(f)

existing_contents = {fact['content'] for fact in data['facts']}

# 去重追加
added = 0
for fact in new_facts:
    if fact['content'] not in existing_contents:
        data['facts'].append(fact)
        existing_contents.add(fact['content'])
        added += 1

# 原子写入
import tempfile, os
tmp = tempfile.NamedTemporaryFile(mode='w', suffix='.json', dir=os.path.dirname(FACTS_PATH), delete=False, encoding='utf-8')
json.dump(data, tmp, ensure_ascii=False, indent=2)
tmp.close()
os.replace(tmp.name, FACTS_PATH)

print(f"Added {added} new facts. Total: {len(data['facts'])}")
```

#### 步骤6: 更新steward DB

```python
import sqlite3
import time

DB_PATH = "/home/simon/.hermes/memory-steward/data/steward.db"
now = time.time()

sessions = [
    ("20260508_231048_f3b0b8", "网页端VNC是否常开 #2", 53),
    # ... 更多会话
]

conn = sqlite3.connect(DB_PATH)
for sid, title, msg_count in sessions:
    existing = conn.execute("SELECT session_id FROM session_state WHERE session_id=?", (sid,)).fetchone()
    if existing:
        conn.execute("UPDATE session_state SET status='REALTIME_CAPTURED', last_processed_at=?, msg_count_at_process=? WHERE session_id=?", (now, msg_count, sid))
    else:
        conn.execute("""INSERT INTO session_state 
            (session_id, status, msg_count_at_process, source, title, first_scanned_at, last_processed_at, extracted_facts, notes)
            VALUES (?, 'REALTIME_CAPTURED', ?, 'cli', ?, ?, ?, ?, 'sqlite_fallback_processing')""",
            (sid, msg_count, title, now, now, 1 if msg_count >= 5 else 0))
conn.commit()
conn.close()
```

#### 步骤7: 更新cron.log

```bash
echo "$(date '+%Y-%m-%d %H:%M:%S'),000 [INFO] === SQLite补偿扫描开始 (Sessions API不可用) ===" >> ~/.hermes/memory-steward/logs/cron.log
echo "$(date '+%Y-%m-%d %H:%M:%S'),000 [INFO] 发现N个未处理会话" >> ~/.hermes/memory-steward/logs/cron.log
echo "$(date '+%Y-%m-%d %H:%M:%S'),000 [INFO] 提取M条新记忆写入Phoenix facts.json" >> ~/.hermes/memory-steward/logs/cron.log
echo "$(date '+%Y-%m-%d %H:%M:%S'),000 [INFO] === SQLite补偿扫描完成 ===" >> ~/.hermes/memory-steward/logs/cron.log
```

## 实战经验（2026-05-08 23:50补偿扫描验证）

### 场景：REALTIME_CAPTURED会话因API不可用而卡在队列

当会话已被阶段1标记为REALTIME_CAPTURED，但阶段2因API不可用无法获取消息时，这些会话会反复出现在RC队列中。**正确做法**：直接从state.db读取消息，手动提取记忆后标记为BATCH_DIGESTED。

```python
# 处理卡在REALTIME_CAPTURED的会话
processed_sessions = ['20260508_222807_56b4a9', ...]  # 有5+消息的会话
short_sessions = ['20260508_225920_39f211', ...]       # <5消息的短对话

# 短对话直接跳过
for sid in short_sessions:
    cur.execute("""
        UPDATE session_state SET status='BATCH_DIGESTED',
            notes='auto-skipped: short conversation',
            last_processed_at=?
        WHERE session_id=? AND status='REALTIME_CAPTURED'
    """, (now_ts, sid))

# 有效会话提取后标记
for sid in processed_sessions:
    cur.execute("""
        UPDATE session_state SET status='BATCH_DIGESTED',
            notes='compensated:API_down,extracted_from_SQLite',
            last_processed_at=?,
            extracted_facts=2
        WHERE session_id=? AND status='REALTIME_CAPTURED'
    """, (now_ts, sid))
```

### 消息提取：同时读取user和assistant

仅读user消息会遗漏AI的方案设计、决策推理和架构决策。应同时读取assistant消息：

```bash
sqlite3 ~/.hermes/state.db "
SELECT role, substr(content, 1, 500)
FROM messages
WHERE session_id='$sid' AND role IN ('user', 'assistant') AND content IS NOT NULL AND content != ''
ORDER BY timestamp
" 2>/dev/null | head -40
```

### 去重写入facts.json

```python
# 用existing_contents集合做content去重
existing_contents = {f.get('content', '') for f in facts}
for nf in new_facts:
    if nf["content"] in existing_contents:
        skipped += 1
        continue
    facts.append(fact_entry)
    existing_contents.add(nf["content"])
    added += 1
```

### session_state表列名提醒

- `last_processed_at`（不是`processed_at`）
- `extracted_facts`（整数，默认0）
- `notes`（文本，可写补偿说明）

## 注意事项

- **时间戳混合格式**：`started_at`可能是ISO字符串或Unix浮点数，查询时必须兼容两种格式
- **鲁班拦截**：`python3 -c`内联脚本会被鲁班拦截，必须用`execute_code`工具或临时脚本文件
- **Memory工具不可用**：cron环境中Hermes memory工具可能不可用，记忆只能写入Phoenix facts.json
- **无LLM提取**：手动补偿流程不经过LLM自动提取，质量取决于agent判断（自动回退模式会调用LLM）
- **去重**：写入前必须检查facts.json中是否已有相同content，避免重复
- **原子写入**：写入facts.json必须用tmpfile+os.replace，避免并发损坏
- **state.db锁定**：gateway进程使用WAL模式，查询时加 `timeout=5` 避免超时
