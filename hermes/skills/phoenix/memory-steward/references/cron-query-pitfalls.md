# Cron Agent 常见查询错误（2026-05-15 实测）

## ⛔ 铁律：查询DB前必须先读 references/

cron agent 凭记忆猜测DB结构，连犯4错：

1. **路径错误**：找 `data/facts.json` → 不存在。facts.json 在 `~/.hermes/phoenix/data/memory/facts.json`
2. **表名错误**：查 `facts` 表 → 不存在。表名是 `memories`
3. **列名错误**：查 `layer` 列 → 不存在。memories 表无 layer 列
4. **类型错误**：对 `created_at`（Unix float）做 `[:16]` 字符串切片 → TypeError

## 正确查询模板

```python
import sqlite3
conn = sqlite3.connect('/home/simon/.hermes/memory-steward/data/steward.db')
c = conn.cursor()

# 活跃记忆统计（⚠️ 三种状态：active / suspended / tombstone）
c.execute('SELECT status, COUNT(*) FROM memories GROUP BY status')
for row in c.fetchall():
    print(f'{row[0]}={row[1]}')

# 最近5条记忆（⚠️ created_at 是 Unix float，用 datetime 格式化）
import datetime
c.execute('SELECT created_at, category, substr(content,1,80), status FROM memories ORDER BY id DESC LIMIT 5')
for row in c.fetchall():
    ts = datetime.datetime.fromtimestamp(row[0]).strftime('%m-%d %H:%M') if row[0] else '?'
    print(f'  [{ts}] {row[1]}: {row[2]}  ({row[3]})')

conn.close()
```

## ⚠️ 表名和状态值速查

| 数据源 | 表名 | 状态值 |
|--------|------|--------|
| steward.db | `session_state`（不是 `sessions`！） | UNPROCESSED / REALTIME_CAPTURED / BATCH_DIGESTED |
| steward.db | `memories`（不是 `facts`！） | active / suspended / tombstone |
| facts.json | `data['facts']` 列表 | active / tomb（不是 tombstone！） |

## 完整 schema 和更多踩坑

见 `references/data-files.md`（完整表结构、列名、常见误操作清单）
