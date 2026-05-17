# Memory Steward 运维数据结构速查

## 关键文件路径

| 文件 | 路径 | 说明 |
|------|------|------|
| steward.db | `~/.hermes/memory-steward/data/steward.db` | 会话状态追踪（session_state表） |
| state.db | `~/.hermes/state.db` | Hermes核心会话数据（sessions表） |
| facts.json (L1) | `~/.hermes/phoenix/data/memory/facts.json` | Phoenix事实记忆库（非memory-steward目录下！） |
| cron.log | `~/.hermes/memory-steward/logs/cron.log` | 扫描日志 |
| run_cron.sh | `~/.hermes/memory-steward/run_cron.sh` | Cron入口脚本 |

## facts.json 结构（2026-05-12 确认）

⚠️ **不是扁平列表**，是嵌套字典：

```json
{
  "facts": [
    {
      "content": "用户决定...",
      "category": "project",
      "importance": 8,
      "source": "session_id",
      "timestamp": "2026-05-12T..."
    },
    ...
  ],
  "corrections": [],
  "luban_command_guard_v1.1": {
    "date": "2026-05-09",
    "fix": "..."
  }
}
```

### 读取facts.json的正确方式

```python
import json
with open(Path("~/.hermes/phoenix/data/memory/facts.json").expanduser()) as f:
    data = json.load(f)
facts = data.get("facts", [])  # ← 必须取 "facts" key
print(f"Active facts: {len(facts)}")
```

### 常见错误

1. **路径错误**：facts.json在 `~/.hermes/phoenix/data/memory/` 下，不在 `~/.hermes/memory-steward/data/` 下
2. **结构错误**：直接 `json.load(f)` 当列表遍历会报错，必须 `data["facts"]`
3. **排序字段**：facts条目不一定有 `id` 字段，用 `timestamp` 排序更可靠
4. **类型混合**：facts列表中偶尔有非dict元素（如float），遍历时需 `isinstance(f, dict)` 防护

## 预检输出解读

```
✅ 无UNPROCESSED积压           → 正常
✅ 无0消息REALTIME_CAPTURED    → 正常
⚠️ {N}个0消息BATCH_DIGESTED    → 可能API有内容但被标0消息，需检查（136个为已知常态）
✅ REALTIME_CAPTURED队列为空   → 正常
📊 facts.json: OK:{N}active     → L1层健康（N持续增长，2026-05-12已达1763）
📊 L1/DB漂移: drift=0         → facts.json与steward.db一致
⚠️ truly_missed: {N}个        → 可运行 detect-missed-extractions.sh --reset 补救（115个为2026-05-12基线）
```

## steward.db 表结构速查（2026-05-12 确认）

### session_state 表

| 列名 | 类型 | 说明 |
|------|------|------|
| session_id | TEXT PK | 会话ID |
| status | TEXT | 状态：UNPROCESSED / REALTIME_CAPTURED / BATCH_DIGESTED |
| msg_count_at_process | INTEGER | 处理时消息数 |
| source | TEXT | 来源：cron / cli / telegram |
| model | TEXT | 使用的模型 |
| title | TEXT | 会话标题 |
| started_at | REAL | Unix时间戳 |
| last_active | REAL | Unix时间戳 |
| first_scanned_at | REAL | Unix时间戳 |
| last_processed_at | REAL | Unix时间戳 |
| extracted_facts | INTEGER | 提取的记忆数 |
| notes | TEXT | 备注 |

### memories 表

| 列名 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PK | 自增ID |
| content | TEXT | 记忆内容 |
| source_type | TEXT | 来源类型，默认 'active_decision' |
| category | TEXT | 分类：project / context / preference 等 |
| importance | INTEGER | 重要性 1-10，默认5 |
| status | TEXT | 状态：active / suspended / tombstone（⚠️ 三种状态！suspended为衰减中间态，2026-05-16实测有465条suspended记录） |
| timestamp_unix | REAL | Unix时间戳 |
| timestamp_human | TEXT | 人类可读时间 |
| tombstone_reason | TEXT | 墓碑原因 |
| tombstone_time | TEXT | 墓碑时间 |
| source_session_id | TEXT | 来源会话ID |
| last_confirmed_at | REAL | 最后确认时间 |
| created_at | REAL | 创建时间 |

### 常用查询

```python
import sqlite3, time
conn = sqlite3.connect('data/steward.db')
c = conn.cursor()

# 最近处理的会话
c.execute('SELECT session_id, status, msg_count_at_process, extracted_facts, last_processed_at, title FROM session_state ORDER BY last_processed_at DESC LIMIT 10')

# 最近提取的记忆
c.execute('SELECT id, source_session_id, category, importance, content, timestamp_human FROM memories ORDER BY id DESC LIMIT 5')

# 按分类统计
c.execute('SELECT category, COUNT(*), AVG(importance) FROM memories WHERE status="active" GROUP BY category')
```

## Cron会话特征

Cron会话（`cron_` 前缀）通常无用户决策/偏好可提取，扫描结果为0条记忆是正常的。
有价值记忆主要来自 `cli` 和 `telegram` 来源的会话。
