#!/bin/bash
# 检测xfyun 500错误导致的漏提取会话
# 用法: bash detect-missed-extractions.sh [--reset] [--verbose]
# --reset: 同时将漏提取会话重置为UNPROCESSED
# --verbose: 显示extracted_facts=0的所有会话及其actual记忆数（区分"计数器Bug"和"真正漏提取"）

DB="$HOME/.hermes/memory-steward/data/steward.db"

echo "=== 漏提取会话检测 ==="
echo "（BATCH_DIGESTED 但 memories表无数据，排除cron会话）"
echo ""

# Truly missed: extracted_facts=0 AND actual memories=0 AND has messages (0-message sessions excluded)
sqlite3 "$DB" "
SELECT s.session_id, s.title, s.status, datetime(s.last_processed_at, 'unixepoch', 'localtime') as processed_at
FROM session_state s
WHERE s.status IN ('BATCH_DIGESTED', 'REALTIME_CAPTURED')
  AND s.extracted_facts = 0
  AND s.session_id NOT LIKE 'cron_%'
  AND s.msg_count_at_process > 0
  AND (SELECT COUNT(*) FROM memories m WHERE m.source_session_id = s.session_id AND m.status='active') = 0
ORDER BY s.last_processed_at DESC;
"

COUNT=$(sqlite3 "$DB" "
SELECT COUNT(*)
FROM session_state s
WHERE s.status IN ('BATCH_DIGESTED', 'REALTIME_CAPTURED')
  AND s.extracted_facts = 0
  AND s.session_id NOT LIKE 'cron_%'
  AND s.msg_count_at_process > 0
  AND (SELECT COUNT(*) FROM memories m WHERE m.source_session_id = s.session_id AND m.status='active') = 0;
")

echo ""
echo "共 $COUNT 个真正漏提取会话（0 facts + 0 actual memories，已排除cron会话）"

# Verbose mode: show all extracted_facts=0 sessions with actual memory counts
if echo "$@" | grep -q "\-\-verbose"; then
    echo ""
    echo "=== 详细诊断：extracted_facts=0 的所有非cron会话 ==="
    sqlite3 -column -header "$DB" "
    SELECT s.session_id,
           COALESCE(NULLIF(s.title,''), '(无标题)') as title,
           s.status,
           s.msg_count_at_process,
           (SELECT COUNT(*) FROM memories m WHERE m.source_session_id = s.session_id AND m.status='active') as actual_memories,
           CASE
             WHEN s.msg_count_at_process = 0 THEN '0消息(正常)'
             WHEN (SELECT COUNT(*) FROM memories m WHERE m.source_session_id = s.session_id AND m.status='active') > 0
             THEN '计数器Bug'
             ELSE '真正漏提取'
           END as diagnosis
    FROM session_state s
    WHERE s.status IN ('BATCH_DIGESTED', 'REALTIME_CAPTURED')
      AND s.extracted_facts = 0
      AND s.session_id NOT LIKE 'cron_%'
    ORDER BY s.last_processed_at DESC;
    "

    TOTAL_ZERO=$(sqlite3 "$DB" "
    SELECT COUNT(*) FROM session_state s
    WHERE s.status IN ('BATCH_DIGESTED', 'REALTIME_CAPTURED')
      AND s.extracted_facts = 0
      AND s.session_id NOT LIKE 'cron_%'
      AND s.msg_count_at_process > 0
    ")
    HAS_ACTUAL=$(sqlite3 "$DB" "
    SELECT COUNT(*) FROM session_state s
    WHERE s.status IN ('BATCH_DIGESTED', 'REALTIME_CAPTURED')
      AND s.extracted_facts = 0
      AND s.session_id NOT LIKE 'cron_%'
      AND s.msg_count_at_process > 0
      AND (SELECT COUNT(*) FROM memories m WHERE m.source_session_id = s.session_id AND m.status='active') > 0
    ")
    ZERO_MSG=$(sqlite3 "$DB" "
    SELECT COUNT(*) FROM session_state s
    WHERE s.status IN ('BATCH_DIGESTED', 'REALTIME_CAPTURED')
      AND s.extracted_facts = 0
      AND s.session_id NOT LIKE 'cron_%'
      AND s.msg_count_at_process = 0
    ")
    echo ""
    echo "汇总: $TOTAL_ZERO 个extracted_facts=0且有消息的会话, 其中 $HAS_ACTUAL 个有实际记忆(计数器Bug), $COUNT 个真正漏提取, $ZERO_MSG 个0消息会话(已排除)"
fi

if echo "$@" | grep -q "\-\-reset" && [ "$COUNT" -gt 0 ]; then
    echo ""
    echo "⚠️  重置 $COUNT 个会话为 UNPROCESSED..."
    
    # Get list of session IDs (exclude 0-message sessions)
    IDS=$(sqlite3 "$DB" "
    SELECT s.session_id
    FROM session_state s
    WHERE s.status IN ('BATCH_DIGESTED', 'REALTIME_CAPTURED')
      AND s.extracted_facts = 0
      AND s.session_id NOT LIKE 'cron_%'
      AND s.msg_count_at_process > 0
      AND (SELECT COUNT(*) FROM memories m WHERE m.source_session_id = s.session_id AND m.status='active') = 0;
    ")
    
    for sid in $IDS; do
        sqlite3 "$DB" "UPDATE session_state SET status='UNPROCESSED', last_processed_at=NULL WHERE session_id='$sid';"
        echo "  ✅ 重置: $sid"
    done
    
    echo ""
    echo "重置完成。运行 'python3 memory_steward.py realtime' 重新处理。"
    echo "注意：UNPROCESSED会话需通过realtime扫描的阶段1发现→REALTIME_CAPTURED→阶段2提取。"
    echo "每轮realtime最多处理3个REALTIME_CAPTURED会话，大量积压需多轮消化。"
fi
