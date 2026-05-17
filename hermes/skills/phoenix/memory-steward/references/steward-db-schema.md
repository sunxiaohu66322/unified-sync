# steward.db 数据库Schema

路径: `~/.hermes/memory-steward/data/steward.db`

⚠️ **不存在 `facts.json` 文件！** 记忆数据全部存储在 steward.db 的 `memories` 表中。预检输出中的 `facts.json: OK:1554active,5tomb` 是 steward.db 的统计摘要，不是指一个实际存在的JSON文件。

## 表结构

### session_state（❌ 不是 `sessions`！）

| 列名 | 类型 | 说明 |
|------|------|------|
| session_id | TEXT PK | 完整会话ID（如 `cron_e3a85f8c206e_20260517_025654`） |
| status | TEXT | 会话处理状态（见下方状态值） |
| msg_count_at_process | INTEGER | 处理时的消息数 |
| source | TEXT | 来源（cron/cli/telegram等） |
| model | TEXT | 使用的模型 |
| title | TEXT | 会话标题 |
| started_at | TEXT | 开始时间 |
| last_active | TEXT | 最后活跃时间 |
| first_scanned_at | TEXT | 首次扫描时间 |
| last_processed_at | TEXT | 最后处理时间 |
| extracted_facts | INTEGER | 提取的事实数 |
| notes | TEXT | 备注 |

### memories（❌ 不是 `facts`！）

| 列名 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PK | 自增ID |
| content | TEXT | 事实正文（❌ 不是 `fact`、`fact_text`、`text`、`fact_content` — 只有 `content` 是正确的） |
| source_type | TEXT | 来源类型 |
| category | TEXT | 分类（project/preference/technique等） |
| importance | INTEGER | 重要性1-10 |
| status | TEXT | 状态值（❌ 不是 `tombstone` 布尔列！见下方状态值） |
| timestamp_unix | REAL | Unix时间戳 |
| timestamp_human | TEXT | 人类可读时间 |
| tombstone_reason | TEXT | 废弃原因 |
| tombstone_time | TEXT | 废弃时间 |
| source_session_id | TEXT | 来源会话ID |
| last_confirmed_at | TEXT | 最后确认时间 |
| created_at | REAL | 创建时间（❌ 不是 `extracted_at`，❌ 是REAL不是TEXT，不能直接切片`[:16]`） |
| recall_count | INTEGER | 召回次数 |

### sqlite_sequence

SQLite自增序列内部表。

## 状态值对照

### session_state.status

| 值 | 说明 |
|----|------|
| UNPROCESSED | 未处理 |
| REALTIME_CAPTURED | 实时扫描已捕获，等待深度整理 |
| BATCH_DIGESTED | 批处理已完成 |

### memories.status

| 值 | 说明 |
|----|------|
| active | 活跃 |
| suspended | 休眠（长期未引用） |
| tombstone | 已废弃 |

⚠️ **三处"废弃"状态名不同**：
- facts.json: `'tomb'`
- steward.db memories.status: `'tombstone'`
- ❌ 不是 `'tombstoned'`

## 常见查询（用 sqlite3 CLI）

```bash
# 会话状态统计
sqlite3 ~/.hermes/memory-steward/data/steward.db "SELECT status, COUNT(*) FROM session_state GROUP BY status;"

# 记忆状态统计
sqlite3 ~/.hermes/memory-steward/data/steward.db "SELECT status, COUNT(*) FROM memories GROUP BY status;"

# 最近处理的会话
sqlite3 ~/.hermes/memory-steward/data/steward.db "SELECT session_id, status, msg_count_at_process, title FROM session_state ORDER BY last_processed_at DESC LIMIT 5;"

# 最新记忆
sqlite3 ~/.hermes/memory-steward/data/steward.db "SELECT id, substr(content,1,80), category, importance FROM memories ORDER BY id DESC LIMIT 5;"

# REALTIME_CAPTURED队列
sqlite3 ~/.hermes/memory-steward/data/steward.db "SELECT COUNT(*) FROM session_state WHERE status='REALTIME_CAPTURED';"
```

## 典型数据量（2026-05-17）

- session_state: ~6000行（绝大多数为BATCH_DIGESTED）
- memories: ~2300行（~1550 active, ~780 suspended, ~1 tombstone）
