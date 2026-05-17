#!/bin/bash
# Memory Steward 报告查询 — cron agent 生成报告时直接运行此脚本
# 用法: bash report-queries.sh [stats|recent|queue|today]
# 无参数时运行全部查询

DB="$HOME/.hermes/memory-steward/data/steward.db"

query_stats() {
    echo "=== 记忆统计 ==="
    sqlite3 "$DB" "SELECT status, COUNT(*) FROM memories GROUP BY status;"
}

query_recent() {
    echo "=== 最近5条活跃记忆 ==="
    sqlite3 "$DB" "SELECT category, substr(content,1,80), importance, timestamp_human FROM memories WHERE status='active' ORDER BY created_at DESC LIMIT 5;"
}

query_queue() {
    echo "=== REALTIME_CAPTURED队列 ==="
    local count=$(sqlite3 "$DB" "SELECT COUNT(*) FROM session_state WHERE status='REALTIME_CAPTURED';")
    echo "待处理: $count"
    if [ "$count" -gt 0 ]; then
        sqlite3 "$DB" "SELECT session_id, title, msg_count_at_process FROM session_state WHERE status='REALTIME_CAPTURED' LIMIT 5;"
    fi
}

query_today() {
    echo "=== 今日处理会话 ==="
    local today_ts=$(python3 -c 'import datetime;print(datetime.datetime.now().replace(hour=0,minute=0,second=0).timestamp())')
    sqlite3 "$DB" "SELECT session_id, status, msg_count_at_process, title FROM session_state WHERE last_processed_at > $today_ts ORDER BY last_processed_at DESC LIMIT 20;"
}

case "${1:-all}" in
    stats)  query_stats  ;;
    recent) query_recent ;;
    queue)  query_queue  ;;
    today)  query_today  ;;
    all)    query_stats; echo; query_recent; echo; query_queue; echo; query_today ;;
    *)      echo "用法: $0 [stats|recent|queue|today|all]" ;;
esac
