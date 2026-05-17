#!/usr/bin/env python3
"""Memory Steward 状态报告 — 一站式查询 facts.json + steward.db 生成健康报告"""
import json, sqlite3, sys
from datetime import datetime, timedelta
from collections import Counter

FACTS_PATH = "/home/simon/.hermes/phoenix/data/memory/facts.json"
DB_PATH = "/home/simon/.hermes/memory-steward/data/steward.db"

def main():
    # === facts.json ===
    with open(FACTS_PATH) as f:
        data = json.load(f)
    facts = data.get("facts", [])
    active = [f for f in facts if f.get("status", "active") == "active"]
    tomb = [f for f in facts if f.get("status") == "tomb"]

    # 近24h新增
    now = datetime.now()
    one_day_ago = (now - timedelta(days=1)).strftime("%Y-%m-%d")
    recent = [f for f in active if f.get("captured_at", f.get("timestamp_human", "")) > one_day_ago]

    print("📊 facts.json 状态:")
    print(f"  总计: {len(facts)} 条")
    print(f"  活跃: {len(active)} 条")
    print(f"  已埋: {len(tomb)} 条")
    print(f"  近24h新增: {len(recent)} 条")

    # 分类分布
    cats = Counter(f.get("category", "unknown") for f in active)
    print("\n  分类分布:")
    for cat, count in cats.most_common():
        print(f"    {cat}: {count}")

    if recent:
        print(f"\n📝 近24h新增记忆 ({len(recent)}条):")
        for f in recent[:10]:
            text = f.get("content", "")[:80]
            src = f.get("source_session_id", "unknown")[:20]
            print(f"  - [{f.get('category','?')}] {text}... (from {src})")

    # === steward.db ===
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # 会话状态分布
    cur.execute("SELECT status, COUNT(*) FROM session_state GROUP BY status")
    rows = cur.fetchall()
    print("\n📋 会话状态分布:")
    for status, count in rows:
        print(f"  {status}: {count}")

    # 记忆状态
    cur.execute("SELECT status, COUNT(*) FROM memories GROUP BY status")
    rows = cur.fetchall()
    print("\n📊 DB记忆状态:")
    for status, count in rows:
        print(f"  {status}: {count}")

    # drift检查
    db_active = next((c for s, c in rows if s == "active"), 0)
    drift = abs(db_active - len(active))
    print(f"\n🔄 L1/DB漂移: {'✅' if drift == 0 else '⚠️'} drift={drift} (DB:{db_active} vs L1:{len(active)})")

    # REALTIME_CAPTURED队列
    cur.execute("SELECT COUNT(*) FROM session_state WHERE status='REALTIME_CAPTURED'")
    rtc = cur.fetchone()[0]
    print(f"\n🔴 REALTIME_CAPTURED队列: {rtc} 个")

    # 最近提取的活跃记忆
    cur.execute("""SELECT content, category, source_session_id, timestamp_human 
                   FROM memories WHERE status='active' ORDER BY id DESC LIMIT 5""")
    rows = cur.fetchall()
    if rows:
        print("\n📝 最近提取的活跃记忆:")
        for content, cat, src, ts in rows:
            print(f"  [{cat}] {content[:70]}... (from {str(src)[:20] if src else '?'}, {ts})")

    # 高消息零记忆会话（非cron）
    cur.execute("""SELECT session_id, msg_count_at_process, title 
                   FROM session_state 
                   WHERE msg_count_at_process > 10 AND extracted_facts = 0 AND source != 'cron'
                   ORDER BY msg_count_at_process DESC LIMIT 5""")
    rows = cur.fetchall()
    if rows:
        print(f"\n⚠️ 消息多但0记忆提取的会话 (非cron):")
        for sid, msgs, title in rows:
            print(f"  {sid[:30]}... | {msgs} msgs | {title}")

    conn.close()

if __name__ == "__main__":
    main()
