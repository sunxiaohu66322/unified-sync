# Manual Catchup — 手动补提取遗漏会话

当 `realtime_scan()` 因分页窗口、API故障等原因遗漏会话时，可直接调用Python函数手动处理。

## 场景

1. 分页窗口遗漏（会话在top-50/200之外）
2. API临时故障导致0条记忆提取
3. 会话被标记为BATCH_DIGESTED但实际漏提取

## 操作步骤

```python
# 1. 找到未处理的会话ID
# 方法A：对比Sessions API和SQLite
# 方法B：用漏提取诊断SQL

# 2. 手动调用提取函数
import sys
sys.path.insert(0, '/home/simon/.hermes/memory-steward')
from memory_steward import (
    init_db, fetch_sessions, fetch_messages,
    estimate_message_timestamps, _extract_and_save, _mark_session
)

init_db()

session_id = '20260507_094817_b63e5e'  # 替换为实际ID

# 获取消息
messages = fetch_messages(session_id, limit=200)
if not messages:
    print(f'No messages for {session_id}')
    exit()

# 获取会话元信息
sessions = fetch_sessions(limit=100)
sess = next((s for s in sessions if s.get('id') == session_id), {})

# 推算时间戳
messages = estimate_message_timestamps(
    messages, sess.get('started_at'), sess.get('last_active')
)

# 提取并保存
count = _extract_and_save(session_id, messages, sess)
_mark_session(session_id, 'BATCH_DIGESTED', sess, sess.get('message_count', len(messages)))
print(f'Extracted {count} memories from {session_id}')
```

## 批量处理多个遗漏会话

```python
missed_ids = ['sid1', 'sid2', 'sid3']
for sid in missed_ids:
    messages = fetch_messages(sid, limit=200)
    if not messages:
        continue
    sessions = fetch_sessions(limit=100)
    sess = next((s for s in sessions if s.get('id') == sid), {})
    messages = estimate_message_timestamps(messages, sess.get('started_at'), sess.get('last_active'))
    count = _extract_and_save(sid, messages, sess)
    _mark_session(sid, 'BATCH_DIGESTED', sess, sess.get('message_count', len(messages)))
    print(f'{sid}: {count} memories')
```

## 0消息BATCH_DIGESTED遗漏会话批量恢复

当会话在0消息时被标记为BATCH_DIGESTED，但后续实际积累了内容时，需批量检查并恢复。

```bash
# 1. 获取API token
TOKEN=$(curl -s http://127.0.0.1:9119/ | grep -oP 'window\.__HERMES_SESSION_TOKEN__="\K[^"]+')

# 2. 批量检查所有0消息BATCH_DIGESTED用户会话
MISSED=""
sqlite3 ~/.hermes/memory-steward/data/steward.db "
SELECT session_id FROM session_state 
WHERE status = 'BATCH_DIGESTED' AND msg_count_at_process = 0 AND session_id NOT LIKE 'cron_%';" | while read sid; do
    msgs=$(curl -s -H "Authorization: Bearer $TOKEN" "http://127.0.0.1:9119/api/sessions/$sid/messages?limit=1&offset=0" 2>/dev/null | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('total',0))" 2>/dev/null)
    if [ "$msgs" != "0" ] && [ -n "$msgs" ]; then
        echo "MISSED: $sid has $msgs messages in API"
        # 记录到临时文件供后续批量UPDATE
        echo "UPDATE session_state SET status='REALTIME_CAPTURED', msg_count_at_process=$msgs, notes='RESET: originally processed with 0 msgs but has content in API' WHERE session_id='$sid';" >> /tmp/ms_reset.sql
    fi
done

# 3. 执行批量重置
if [ -f /tmp/ms_reset.sql ] && [ -s /tmp/ms_reset.sql ]; then
    sqlite3 ~/.hermes/memory-steward/data/steward.db < /tmp/ms_reset.sql
    echo "Reset $(wc -l < /tmp/ms_reset.sql) sessions"
    rm /tmp/ms_reset.sql
fi

# 4. 连续运行realtime扫描消化（每轮处理3个REALTIME_CAPTURED会话）
# 根据积压数量决定运行次数：ceil(积压数/3)
BACKLOG=$(sqlite3 ~/.hermes/memory-steward/data/steward.db "SELECT COUNT(*) FROM session_state WHERE status='REALTIME_CAPTURED' AND session_id NOT LIKE 'cron_%'")
ROUNDS=$(( (BACKLOG + 2) / 3 ))
echo "Need ~$ROUNDS rounds to process $BACKLOG sessions"
for i in $(seq 1 $ROUNDS); do
    echo "Round $i/$ROUNDS..."
    cd ~/.hermes/memory-steward && timeout 180 bash run_cron.sh realtime
    sleep 3
done

# 5. 验证：确认所有REALTIME_CAPTURED已消化
sqlite3 ~/.hermes/memory-steward/data/steward.db "SELECT COUNT(*) FROM session_state WHERE status='REALTIME_CAPTURED'"
```

**注意**：
- 步骤2的API调用可能较慢（每个会话1次curl），大量会话时考虑并行化
- 步骤4每轮realtime扫描约需30-60秒（含LLM调用），总耗时 = ROUNDS × 60秒
- 大型会话（>400消息）可能触发xfyun超时，部分提取的记忆已写入，未提取部分需后续batch补充

## SQLite→Phoenix L1漂移修复（一键同步）

当SQLite memories表有记录但Phoenix facts.json缺失时（drift > 0），用以下脚本一次性补齐：

```python
# /tmp/ms_sync_drift.py
import sqlite3, json, os, time

# 读取SQLite
conn = sqlite3.connect(os.path.expanduser('~/.hermes/memory-steward/data/steward.db'))
rows = conn.execute('''
    SELECT content, source_type, category, importance, timestamp_unix, timestamp_human, source_session_id
    FROM memories WHERE status='active'
''').fetchall()
conn.close()

# 读取Phoenix
facts_path = os.path.expanduser('~/.hermes/phoenix/data/memory/facts.json')
with open(facts_path) as f:
    phoenix_data = json.load(f)
phoenix_facts = phoenix_data.get('facts', [])
phoenix_contents = set(f.get('content', '') for f in phoenix_facts)

# 找出缺失并追加
added = 0
for content, source_type, category, importance, ts_unix, ts_human, source_sid in rows:
    if content not in phoenix_contents:
        new_fact = {
            'content': content,
            'category': category,
            'importance': importance,
            'source': 'memory_steward',
            'source_session_id': source_sid or '',
            'source_type': source_type,
            'timestamp': ts_unix or time.time(),
            'timestamp_human': ts_human or '',
            'status': 'active',
            'permanent': importance >= 8 if importance else False,
        }
        phoenix_facts.append(new_fact)
        phoenix_contents.add(content)
        added += 1

phoenix_data['facts'] = phoenix_facts

# 原子写入
import tempfile
tmp_path = facts_path + '.tmp'
with open(tmp_path, 'w', encoding='utf-8') as f:
    json.dump(phoenix_data, f, ensure_ascii=False, indent=2)
os.replace(tmp_path, facts_path)

print(f'Synced {added} missing facts to Phoenix L1')
print(f'Total Phoenix facts now: {len(phoenix_facts)}')
```

**运行**：`python3 /tmp/ms_sync_drift.py`

**注意**：
- 此脚本用 `content` 字符串精确匹配做去重，不处理语义相似但措辞不同的重复
- 写入后应验证：`python3 -c "import json; d=json.load(open('~/.hermes/phoenix/data/memory/facts.json')); print(len(d.get('facts',[])))"`
- 如果drift持续增长，说明 `_write_json_atomic()` 或 `write_to_phoenix_facts()` 有写入丢失，需排查

## 注意事项

- `fetch_sessions(limit=100)` 可能需要多次调用（offset分页）才能找到目标会话
- `_extract_and_save()` 会调用LLM API，每个segment约需5-10秒
- 提取的记忆会同时写入：Phoenix facts.json (L1)、memory_l2.json (L2)、self_wiring_kg.json (KG)、本地SQLite
- 如果会话已在session_state表中（BATCH_DIGESTED状态），`_mark_session()` 会用INSERT OR REPLACE更新
