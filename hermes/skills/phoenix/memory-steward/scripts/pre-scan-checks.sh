#!/bin/bash
# Memory Steward 预检脚本 — 在 run_cron.sh realtime 之前运行
# 用法: bash ~/.hermes/memory-steward/scripts/pre-scan-checks.sh
# 返回0=正常, 返回1=有修复动作

DB="$HOME/.hermes/memory-steward/data/steward.db"
FIXED=0

echo "=== Memory Steward 预检 $(date '+%H:%M:%S') ==="

# ① UNPROCESSED积压检查+解救
UNPROCESSED=$(sqlite3 "$DB" "SELECT COUNT(*) FROM session_state WHERE status='UNPROCESSED'" 2>/dev/null)
if [ "$UNPROCESSED" -gt 0 ]; then
  sqlite3 "$DB" "UPDATE session_state SET status='REALTIME_CAPTURED' WHERE status='UNPROCESSED'"
  echo "✅ 解救 $UNPROCESSED 个UNPROCESSED会话"
  FIXED=1
else
  echo "✅ 无UNPROCESSED积压"
fi

# ② 0消息REALTIME_CAPTURED清理
ZEROMSG=$(sqlite3 "$DB" "SELECT COUNT(*) FROM session_state WHERE status='REALTIME_CAPTURED' AND msg_count_at_process=0" 2>/dev/null)
if [ "$ZEROMSG" -gt 0 ]; then
  sqlite3 "$DB" "UPDATE session_state SET status='BATCH_DIGESTED', notes='auto-skipped: 0 messages, API cannot retrieve' WHERE status='REALTIME_CAPTURED' AND msg_count_at_process=0"
  echo "✅ 清理 $ZEROMSG 个0消息REALTIME_CAPTURED会话"
  FIXED=1
else
  echo "✅ 无0消息REALTIME_CAPTURED"
fi

# ③ 0消息BATCH_DIGESTED遗漏警告
ZERODIGEST=$(sqlite3 "$DB" "SELECT COUNT(*) FROM session_state WHERE status='BATCH_DIGESTED' AND msg_count_at_process=0 AND session_id NOT LIKE 'cron_%'" 2>/dev/null)
if [ "$ZERODIGEST" -gt 0 ]; then
  echo "⚠️ 发现 $ZERODIGEST 个0消息BATCH_DIGESTED用户会话，需检查API中是否有内容"
fi

# ④ REALTIME_CAPTURED队列概览（非cron）
RC_COUNT=$(sqlite3 "$DB" "SELECT COUNT(*) FROM session_state WHERE status='REALTIME_CAPTURED' AND session_id NOT LIKE 'cron_%'" 2>/dev/null)
if [ "$RC_COUNT" -gt 0 ]; then
  echo "📋 REALTIME_CAPTURED队列: $RC_COUNT 个非cron会话待处理"
  sqlite3 "$DB" "SELECT session_id, msg_count_at_process, substr(title,1,50) FROM session_state WHERE status='REALTIME_CAPTURED' AND session_id NOT LIKE 'cron_%'" -header -column 2>/dev/null
else
  echo "✅ REALTIME_CAPTURED队列为空"
fi

# ⑤ 快速facts.json健康检查
FACTS_STATUS=$(python3 -c "
import json
try:
    with open('$HOME/.hermes/phoenix/data/memory/facts.json') as f:
        d = json.load(f)
    if isinstance(d, str):
        print('CORRUPT:double_serialized')
    elif isinstance(d, dict):
        facts = d.get('facts', [])
        active = sum(1 for f in facts if f.get('status') == 'active')
        tomb = sum(1 for f in facts if f.get('status') == 'tombstone')
        print(f'OK:{active}active,{tomb}tomb,{len(facts)}total')
    else:
        print('CORRUPT:unexpected_type')
except Exception as e:
    print(f'ERROR:{e}')
" 2>/dev/null)
echo "📊 facts.json: $FACTS_STATUS"

# ⑥ L1/DB漂移检查+自动修复（drift>50标🔴，>10标⚠️；drift<-50标🔴反向，<-10标⚠️反向）
# 当drift>50或drift<-10时，自动触发修复（正向：DB→L1补写；反向：L1→DB补写后全量同步）
DRIFT_INFO=$(python3 -c "
import json, sqlite3
try:
    conn = sqlite3.connect('$HOME/.hermes/memory-steward/data/steward.db')
    cur = conn.cursor()
    cur.execute(\"SELECT COUNT(*) FROM memories WHERE status='active'\")
    db_count = cur.fetchone()[0]
    conn.close()
    with open('$HOME/.hermes/phoenix/data/memory/facts.json') as f:
        d = json.load(f)
    facts_active = sum(1 for f in d.get('facts', []) if isinstance(f, dict) and f.get('status') == 'active')
    drift = db_count - facts_active
    if drift > 50:
        print(f'🔴 drift={drift} (DB:{db_count} vs L1:{facts_active})')
    elif drift > 10:
        print(f'⚠️ drift={drift} (DB:{db_count} vs L1:{facts_active})')
    elif drift < -50:
        print(f'🔴 drift={drift} REVERSE (DB:{db_count} vs L1:{facts_active})')
    elif drift < -10:
        print(f'⚠️ drift={drift} REVERSE (DB:{db_count} vs L1:{facts_active})')
    else:
        print(f'✅ drift={drift} (DB:{db_count} vs L1:{facts_active})')
except Exception as e:
    print(f'ERROR:{e}')
" 2>/dev/null)
echo "📊 L1/DB漂移: $DRIFT_INFO"

# ⑥b 漂移自动修复（drift>50正向或drift<-10反向时触发）
if echo "$DRIFT_INFO" | grep -qE "🔴|⚠️" && echo "$DRIFT_INFO" | grep -qE "drift=(-[0-9]+|[0-9]{2,})"; then
    DRIFT_NUM=$(echo "$DRIFT_INFO" | grep -oP 'drift=\K[-]?[0-9]+')
    IS_REVERSE=$(echo "$DRIFT_INFO" | grep -q "REVERSE" && echo "1" || echo "0")
    echo "🔧 漂移自动修复: drift=$DRIFT_NUM, reverse=$IS_REVERSE..."
    python3 - << 'PYEOF' 2>/dev/null
import json, sqlite3, time, datetime, tempfile, os

HOME = os.environ.get('HOME', '/home/simon')
DB_PATH = os.path.expanduser(HOME + '/.hermes/memory-steward/data/steward.db')
FACTS_PATH = os.path.expanduser(HOME + '/.hermes/phoenix/data/memory/facts.json')

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row
cur = conn.cursor()
cur.execute("SELECT content, category, importance, source_session_id, timestamp_unix, timestamp_human, status, source_type FROM memories WHERE status='active'")
db_memories = cur.fetchall()
conn.close()

with open(FACTS_PATH, 'r', encoding='utf-8') as f:
    d = json.load(f)

# Detect reverse drift
l1_facts = d.get('facts', [])
l1_active = [f for f in l1_facts if isinstance(f, dict) and f.get('status') == 'active']
db_contents = set(m['content'] for m in db_memories)
l1_only = [f for f in l1_active if f.get('content', '') not in db_contents]

if l1_only:
    # Reverse drift: L1 has entries not in DB — add them to DB first
    print(f"INFO: Reverse drift — L1 has {len(l1_only)} entries not in DB, inserting into DB first...")
    conn2 = sqlite3.connect(DB_PATH)
    cur2 = conn2.cursor()
    for f in l1_only:
        cur2.execute("INSERT OR IGNORE INTO memories (content, category, importance, source_session_id, timestamp_unix, timestamp_human, status, source_type, created_at) VALUES (?, ?, ?, ?, ?, ?, 'active', ?, ?)",
            (f.get('content',''), f.get('category','context'), f.get('importance',5), f.get('source_session_id',''), f.get('timestamp', time.time()), f.get('timestamp_human',''), f.get('source_type','steward'), time.time()))
    conn2.commit()
    conn2.close()
    print(f"DBG: Inserted {len(l1_only)} entries into DB")
    # Re-read DB after insert
    conn3 = sqlite3.connect(DB_PATH)
    conn3.row_factory = sqlite3.Row
    cur3 = conn3.cursor()
    cur3.execute("SELECT content, category, importance, source_session_id, timestamp_unix, timestamp_human, status, source_type FROM memories WHERE status='active'")
    db_memories = cur3.fetchall()
    conn3.close()

# Full sync: rebuild facts.json from DB
tombstoned = [f for f in l1_facts if isinstance(f, dict) and f.get('status') in ('tombstone', 'tombstoned')]
new_facts = []
for m in db_memories:
    new_facts.append({
        'content': m['content'],
        'category': m['category'] or 'context',
        'importance': m['importance'] or 5,
        'source_session_id': m['source_session_id'] or '',
        'source': m['source_type'] or 'steward',
        'source_type': m['source_type'] or 'steward',
        'timestamp': m['timestamp_unix'] or time.time(),
        'timestamp_human': m['timestamp_human'] or datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),
        'status': 'active',
        'permanent': False
    })
new_facts.extend(tombstoned)
d['facts'] = new_facts
tmp = FACTS_PATH + '.tmp'
with open(tmp, 'w', encoding='utf-8') as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
os.replace(tmp, FACTS_PATH)
print(f"FULLSYNC: {len(new_facts)-len(tombstoned)} active + {len(tombstoned)} tombstone = {len(new_facts)} total")
PYEOF
    FIXED=1
fi

# ⑦ truly_missed会话快速计数（非cron，msg>0，actual=0）
TRULY_MISSED=$(sqlite3 "$DB" "
SELECT COUNT(*) FROM session_state s
WHERE s.status IN ('BATCH_DIGESTED', 'REALTIME_CAPTURED')
  AND s.extracted_facts = 0
  AND s.session_id NOT LIKE 'cron_%'
  AND s.msg_count_at_process > 0
  AND (SELECT COUNT(*) FROM memories m WHERE m.source_session_id = s.session_id AND m.status='active') = 0
" 2>/dev/null)
if [ "$TRULY_MISSED" -gt 0 ]; then
  echo "⚠️ truly_missed: $TRULY_MISSED 个会话（运行 detect-missed-extractions.sh --reset 可补救）"
  # 显示TOP3高消息数漏提取会话
  sqlite3 "$DB" "
  SELECT s.session_id, s.msg_count_at_process, substr(s.title,1,40)
  FROM session_state s
  WHERE s.status IN ('BATCH_DIGESTED', 'REALTIME_CAPTURED')
    AND s.extracted_facts = 0 AND s.session_id NOT LIKE 'cron_%'
    AND s.msg_count_at_process > 0
    AND (SELECT COUNT(*) FROM memories m WHERE m.source_session_id = s.session_id AND m.status='active') = 0
  ORDER BY s.msg_count_at_process DESC LIMIT 3" -header -column 2>/dev/null
else
  echo "✅ 无truly_missed会话"
fi

echo "=== 预检完成 ==="
exit $FIXED
