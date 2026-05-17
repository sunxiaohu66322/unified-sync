# Memory Steward 数据文件参考

## 文件位置

| 文件 | 路径 | 说明 |
|------|------|------|
| steward.db | `~/.hermes/memory-steward/data/steward.db` | 主数据库（记忆+会话状态） |
| changelog.md | `~/.hermes/memory-steward/data/changelog.md` | 变更日志 |
| cron.log | `~/.hermes/memory-steward/logs/cron.log` | Cron扫描日志 |
| steward.log | `~/.hermes/memory-steward/logs/steward.log` | 详细运行日志 |

> ⚠️ **数据双写**：记忆数据同时存在于 `steward.db` 的 `memories` 表和 `~/.hermes/phoenix/data/memory/facts.json`。预检输出中的 `facts.json: OK:1671active` 来自 facts.json 文件的实际统计。steward.db 是主存储，facts.json 是 Phoenix L1 层同步副本。如需查询事实，优先读 facts.json（`data['facts']` 列表）。facts.json 的完整结构见 `references/facts-json-structure.md`。

## steward.db 结构

### memories 表（主记忆存储）

| 列名 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| id | INTEGER | PK自增 | 主键 |
| content | TEXT | 必填 | 记忆内容文本 |
| source_type | TEXT | 'active_decision' | 来源类型（active_decision等） |
| category | TEXT | 'context' | 分类（project/preference/decision/context等） |
| importance | INTEGER | 5 | 重要度 1-10 |
| status | TEXT | 'active' | 状态（active/suspended/tombstone） |
| timestamp_unix | REAL | — | Unix时间戳 |
| timestamp_human | TEXT | — | 人类可读时间 |
| tombstone_reason | TEXT | — | 墓碑原因 |
| tombstone_time | TEXT | — | 墓碑时间 |
| source_session_id | TEXT | — | 来源会话ID |
| last_confirmed_at | REAL | — | 最后确认时间 |
| created_at | REAL | 必填 | 创建时间 |
| recall_count | INTEGER | 0 | 召回次数 |

### session_state 表（会话扫描状态）

| 列名 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| session_id | TEXT | PK | 会话ID |
| status | TEXT | 'UNPROCESSED' | 状态（UNPROCESSED/REALTIME_CAPTURED/BATCH_DIGESTED等） |
| msg_count_at_process | INTEGER | 0 | 处理时消息数 |
| source | TEXT | — | 来源（cron/telegram/webui等） |
| model | TEXT | — | 使用的模型 |
| title | TEXT | — | 会话标题 |
| started_at | REAL | — | 开始时间 |
| last_active | REAL | — | 最后活跃时间 |
| first_scanned_at | REAL | — | 首次扫描时间 |
| last_processed_at | REAL | — | 最后处理时间 |
| extracted_facts | INTEGER | 0 | 提取的事实数 |
| notes | TEXT | — | 备注 |

## 查询活跃记忆的正确方式

```python
import sqlite3, datetime
conn = sqlite3.connect('/home/simon/.hermes/memory-steward/data/steward.db')
c = conn.cursor()

# 活跃记忆统计
c.execute('SELECT status, COUNT(*) FROM memories GROUP BY status')
print('By status:', c.fetchall())

# 最近5条记忆
c.execute('''SELECT category, content, source_session_id, created_at 
             FROM memories WHERE status="active" ORDER BY created_at DESC LIMIT 5''')
for row in c.fetchall():
    print(f'  [{row[0]}] {row[1][:80]}  (src={row[2][:20] if row[2] else "?"})')

# REALTIME_CAPTURED队列
c.execute("SELECT COUNT(*) FROM session_state WHERE status='REALTIME_CAPTURED'")
print('REALTIME_CAPTURED remaining:', c.fetchone()[0])

conn.close()
```

### 查询今日处理会话（⚠️ last_processed_at 是 Unix float，不是 ISO 字符串）

```python
import sqlite3, datetime
conn = sqlite3.connect('/home/simon/.hermes/memory-steward/data/steward.db')
c = conn.cursor()

# ⚠️ session_state 的时间列（started_at, last_active, last_processed_at等）都是 Unix float
# 不能用 LIKE '2026-05-14%' 过滤，必须转成 Unix timestamp 比较
today_start = datetime.datetime.now().replace(hour=0, minute=0, second=0).timestamp()
c.execute('''SELECT session_id, status, msg_count_at_process, title, last_processed_at 
             FROM session_state WHERE last_processed_at > ? ORDER BY last_processed_at DESC LIMIT 20''', 
          (today_start,))
for row in c.fetchall():
    sid, status, msgs, title, ts = row
    t = datetime.datetime.fromtimestamp(ts).strftime('%H:%M')
    print(f'  {t} | {sid[:25]} | {msgs}msg | {(title or "无标题")[:35]}')

conn.close()
```

### 查询今日新增记忆

```python
import sqlite3, datetime
conn = sqlite3.connect('/home/simon/.hermes/memory-steward/data/steward.db')
c = conn.cursor()
today_start = datetime.datetime.now().replace(hour=0, minute=0, second=0).timestamp()
c.execute('SELECT COUNT(*) FROM memories WHERE timestamp_unix > ?', (today_start,))
print('今日新增记忆:', c.fetchone()[0])
conn.close()
```

## 记忆状态分布基线（2026-05-15实测）

- active: 1671 (78%)
- suspended: 465 (22%) — 衰减降级的休眠记忆，不计入facts.json active数
- tombstone: 1 (<1%)

⚠️ **suspended 记忆占比约22%是正常基线**。如果suspended占比突增（>40%），可能是衰减阈值设置过激进。suspended记忆仍保留在DB中，可通过re-confirmation恢复为active。

## 记忆状态生命周期

```
active → suspended → tombstone
  ↑         ↓
  └─(re-confirmed)
```

- **active**: 正常活跃记忆，可被召回
- **suspended**: 休眠记忆（衰减降级）。长时间未被确认的记忆自动降级，日志中显示为"记忆休眠"。仍保留在DB中，importance不变，但不再出现在facts.json活跃列表中。可通过re-confirmation恢复为active。⚠️ suspended记忆**不计入facts.json的active数**，所以DB active数可能远小于DB总记录数（2026-05-15实测：DB active=1671, suspended≈465, tombstone=1）。drift只比较DB.active vs facts.json.active，suspended不影响drift
- **tombstone**: 已确认过时的记忆（如用户放弃某方案），标记有tombstone_reason和tombstone_time

衰减机制：cron batch运行时执行衰减检查，将长期未确认的active记忆降级为suspended。日志格式：`[INFO] 记忆休眠: [内容前缀]` 和 `[INFO] 衰减检查: N条记忆降级为休眠`

## 预检输出解读

预检中的 `facts.json: OK:NNNNactive,Ntomb,NNNNtotal` 来自 `~/.hermes/phoenix/data/memory/facts.json` 的实际统计（该文件仍存在，是 Phoenix L1 层同步副本）。drift=0 表示 DB memories 表与 facts.json 的 **active 计数** 一致。2026-05-15实测：facts.json有1671active,5tomb,1676total。

> ⚠️ **drift 只检查 active 计数，不检查 tombstone/suspended**：drift=0 仅意味着 `DB.active == facts.json.active`。tombstone 计数可能不一致（如 DB 有 1 条 tombstone 但 facts.json 有 5 条 tomb），这是已知盲区。报告 drift=0 时不要声称"数据完全一致"，只说"active 计数一致"。

## 会话状态分布（基线参考）

2026-05-15实测：5035个会话全部为 `BATCH_DIGESTED`，`REALTIME_CAPTURED` 队列通常为0（cron每5分钟清空）。如果REALTIME_CAPTURED持续>0，说明阶段2 LLM提取卡住或API异常。

## 记忆分类分布（基线参考）

2026-05-15实测（1671 active facts）：project ~1172 (71%) | context ~202 (12%) | preference ~179 (11%) | correction ~86 (5%) | lesson ~1 (<1%)。

异常信号：如果 preference 或 correction 占比突增（>20%），可能是提取逻辑误判（cron会话不应产生大量 preference/correction）。

## 会话总量增长趋势

- 2026-05-15 17:00: 5035 会话（BATCH_DIGESTED），1671 active facts
- 日增量约 10-20 会话，5-15 条新 facts

## 常见误操作

- ✅ 读取 `~/.hermes/phoenix/data/memory/facts.json` — 文件存在，是 Phoenix L1 层同步副本，结构为 `{"facts": [...], "corrections": [...], ...}`
- ❌ 在 `~/.hermes/memory-steward/data/` 下找 facts.json — 不在那里（facts.json 在 `~/.hermes/phoenix/data/memory/`）
- ⚠️ **extracted_memories.json 不是 facts.json**：`~/.hermes/phoenix/data/extracted_memories.json` 是 Phoenix 自身的旧格式提取文件（~178条，字段为 `content/category/confidence/source/extracted_at`），与 steward 的 facts.json 完全不同。不要混淆两者。查询 steward 记忆用 facts.json 或 steward.db，不要用 extracted_memories.json。
- ❌ 用 `memories.fact` 列名查询 — 列名是 `content`，不是 `fact`
- ❌ 用 `memories.source` 列名查询 — 列名是 `source_session_id`
- ❌ 用 `session_state.msg_count` 列名查询 — 列名是 `msg_count_at_process`
- ✅ 用 `content` 访问记忆文本
- ✅ 用 `source_session_id` 访问来源会话
- ✅ 用 `msg_count_at_process` 访问消息计数
- ❌ 用 `memories.confidence` 列名查询 — 该列不存在（importance 是唯一的数值评级字段）
- ❌ 用 `memories.state` 列名查询 — 列名是 `status`，不是 `state`
- ❌ 用 `session_state.state` 列名查询 — 列名是 `status`，不是 `state`
- ❌ 查询 `status='dormant'` — 休眠状态在DB中是 `suspended`，不是 `dormant`（facts.json中也没有dormant状态）
- ❌ 查询 `status='tombstoned'` — 墓碑状态在DB中是 `tombstone`，不是 `tombstoned`（facts.json中是 `tomb`）。三处状态值不同：**steward.db=`tombstone`，facts.json=`tomb`，❌错误=`tombstoned`**。这是最高频踩坑之一，每次查询前默念一遍
- ❌ 查询表名 `sessions` — 该表不存在，会话状态表名是 `session_state`（只有 `memories` 和 `session_state` 两张表）
- ❌ 查询列名 `is_active` — 该列不存在。memories 表用 `status` 列（值为 `active`/`suspended`/`tombstone`），不是布尔 `is_active`。facts.json 中也没有 `is_active` 字段，用 `status` 字段（值为 `active`/`tomb`）
- ❌ 查询列名 `fact_key`/`fact_value` — 这些列不存在。memories 表用 `content` 存事实正文，`source_session_id` 存来源。facts.json 也用 `content`，没有 `fact_key`/`fact_value`
- ❌ 把 `data['facts']` 当 dict 遍历 — `data['facts']` 是 list，不是 dict。遍历用 `for f in data['facts']`，不能用 `.items()`
- ❌ 用 `sqlite3 db_path "SQL"` 管道方式查询 — shell管道会把db文件内容当SQL执行，必须直接 `sqlite3 db_path "SQL"`
- ❌ 用 `LIKE '2026-05-14%'` 过滤 `session_state` 时间列 — 这些列是 Unix float（如 `1778742686.12`），不是 ISO 字符串。必须先 `datetime.now().replace(hour=0).timestamp()` 转成 Unix timestamp 再用 `>` 比较
- ❌ 用 `LIKE '2026-05-14%'` 过滤 `memories` 时间列 — `timestamp_unix` 和 `created_at` 也是 Unix float，同理

## 查询 steward.db 的推荐方式

### 方式1：sqlite3 CLI（推荐，最可靠）

```bash
cd ~/.hermes/memory-steward
sqlite3 data/steward.db "SELECT status, COUNT(*) FROM memories GROUP BY status;"
sqlite3 data/steward.db "SELECT id, category, substr(content,1,80), status FROM memories ORDER BY created_at DESC LIMIT 10;"
sqlite3 data/steward.db "SELECT session_id, status, msg_count_at_process, title FROM session_state WHERE status='REALTIME_CAPTURED' LIMIT 10;"
```

> ⚠️ **务必加 LIMIT**：session_state 表有 5000+ 行，不加 LIMIT 会输出大量内容导致截断

### 方式2：Python 脚本文件（复杂查询）

鲁班会拦截 `.py` 文件写入，不能直接 `write_file` 创建临时 `.py` 脚本。替代方案：
- 用 `sqlite3` CLI 完成简单查询
- 复杂查询用 Python heredoc 写入 `.txt` 再 `mv` 为 `.py`（不推荐，绕过鲁班）
- 或直接在 `execute_code` 中用 `sqlite3` 模块（注意引号转义问题）

### ❌ 不推荐：execute_code 内联 Python 查询

```python
# ❌ 这种写法在 execute_code 中经常因引号嵌套/转义失败
result = terminal(command="cd ~/.hermes/memory-steward && python3 -c 'import sqlite3; ...'")
```

内联 Python 的引号嵌套（单引号套双引号套单引号）极易出错，且鲁班拦截 `.py` 文件写入。
**优先用 sqlite3 CLI**，简单可靠无转义问题。
