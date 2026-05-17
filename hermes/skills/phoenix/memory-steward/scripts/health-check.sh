#!/bin/bash
# Memory Steward 健康检查 — 快速查询当前状态
# 用法: bash scripts/health-check.sh
cd ~/.hermes/memory-steward

echo "=== Memory Steward 健康检查 $(date '+%Y-%m-%d %H:%M') ==="

# 1. facts.json 统计（正确路径！）
FACTS_FILE="$HOME/.hermes/phoenix/data/memory/facts.json"
if [ -f "$FACTS_FILE" ]; then
    python3 -c "
import json
with open('$FACTS_FILE') as f:
    data = json.load(f)
facts = data.get('facts', [])
active = [f for f in facts if f.get('status') == 'active']
tomb = [f for f in facts if f.get('status') == 'tombstone']
print(f'📊 facts.json: {len(active)} active, {len(tomb)} tombstone')
"
else
    echo "❌ facts.json 不存在于 $FACTS_FILE"
fi

# 2. steward.db 统计
python3 -c "
import sqlite3
conn = sqlite3.connect('data/steward.db')
c = conn.cursor()

# 记忆统计
c.execute('SELECT status, COUNT(*) FROM memories GROUP BY status')
for row in c.fetchall():
    print(f'📊 DB memories {row[0]}: {row[1]}')

# 会话状态统计
c.execute('SELECT status, COUNT(*) FROM session_state GROUP BY status')
for row in c.fetchall():
    print(f'📊 DB sessions {row[0]}: {row[1]}')

# REALTIME_CAPTURED队列
c.execute(\"SELECT COUNT(*) FROM session_state WHERE status='REALTIME_CAPTURED'\")
rtc = c.fetchone()[0]
if rtc > 0:
    print(f'⚠️ REALTIME_CAPTURED待处理: {rtc}')
else:
    print('✅ REALTIME_CAPTURED队列清空')

# L1/DB漂移
c.execute(\"SELECT COUNT(*) FROM memories WHERE status='active'\")
db_active = c.fetchone()[0]
# 与facts.json对比
import json
with open('$FACTS_FILE') as f:
    facts_data = json.load(f)
l1_active = len([f for f in facts_data.get('facts', []) if f.get('status') == 'active'])
drift = abs(db_active - l1_active)
if drift == 0:
    print(f'✅ L1/DB漂移: drift=0 (DB:{db_active} vs L1:{l1_active})')
else:
    print(f'⚠️ L1/DB漂移: drift={drift} (DB:{db_active} vs L1:{l1_active})')

# 最近3条记忆
c.execute('''SELECT category, content, importance, timestamp_human 
             FROM memories WHERE status=\"active\" ORDER BY created_at DESC LIMIT 3''')
rows = c.fetchall()
if rows:
    print('\\n📝 最近3条记忆:')
    for r in rows:
        print(f'  [{r[0]}] 重要性{r[2]} | {r[3]} | {r[1][:60]}')

conn.close()
"

# 3. 日志尾部
echo ""
echo "📋 最近扫描日志 (最后5行):"
tail -5 logs/cron.log 2>/dev/null || echo "  无日志"
