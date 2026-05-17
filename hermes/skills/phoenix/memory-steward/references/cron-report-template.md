# Memory Steward Cron运行报告模板

## ⛔ 强制：报告必须包含的4个段（缺一不可）

```
□ 预检结果（✅已执行 或 ⚠️未执行+补救结果）
□ 扫描结果（阶段1+阶段2处理数）
□ 系统总览表（会话状态分布 + 记忆分类计数 + L1 facts/tombstone + 漂移值 + 重复率 + L2 + KG）
□ 健康状态（API连接 + LLM Provider + 积压数 + UNPROCESSED + 0消息RC）
```

> 🔴 2026-05-08 01:17：Cron agent扫描后仅输出3行摘要就结束，跳过整个报告流程。
> 此检查清单确保每份报告都包含最低必要信息。

## 标准报告结构

```
## 📊 Memory Steward 实时扫描报告 — {date} {time}

### 预检结果
预检: ✅ 已执行 (解救N个UNPROCESSED, 清理N个0消息RC, 漂移=N, truly_missed=N)
> 如果此段缺失或显示"⚠️ 未执行"，报告无效。

### 扫描结果
| 阶段 | 结果 |
|------|------|
| 阶段1（新发现） | N 个新会话 |
| 阶段2（REALTIME_CAPTURED处理） | N 个会话成功处理 |

### 本次处理的会话
| 会话 | 消息数 | 提取记忆数 | 耗时 |
|------|--------|-----------|------|
| {session_id} ({title}) | N条 | N条 | ~Ns |

### 本次新增关键记忆
1. **[{category}/importance:{N}]** {content}
...

### 系统总览
| 指标 | 数值 |
|------|------|
| 总活跃记忆 | N条 |
| 墓碑记忆 | N条 (N% 占比) |
| 项目决策 (project) | N条 |
| 偏好 (preference) | N条 |
| 上下文事实 (context) | N条 |
| 纠正 (correction) | N条 |
| 已消化会话 (BATCH_DIGESTED) | N个 |
| 待处理会话 (REALTIME_CAPTURED) | N个 |
| L1 facts.json | N条 facts, N条 corrections, N条 tombstone |
| L1重复率(active-only) | N% (N条重复/N条active) |
| DB↔facts.json漂移 | N条 (DB active:N / L1 active:N / L1 tombstone:N) |
| L2 memory_l2.json | project:N / preference:N / context:N / correction:N |
| 知识图谱 | N实体, N关系 |

### 知识图谱更新
新增实体：{entity_names}

> ⚠️ **注意**：当前KG实体质量低（多为记忆原文而非提炼实体，mention_count普遍为1，关系数为0）。
> 如KG实体数<20且关系数=0，报告中此段可简化为"KG暂无有效更新（实体质量待优化）"，不必逐条列出。

### REALTIME_CAPTURED队列（如有非cron会话）
| 会话ID | 消息数 | 标题 |
|--------|--------|------|
| {session_id} | {msg_count} | {title} |

> cron_前缀的会话在队列中是正常的（0记忆预期），无需干预。仅需关注非cron会话。

### 🧹 清理操作（如有）
- 清理N个0消息REALTIME_CAPTURED会话（释放阶段2队列槽位）

### 健康状态
- ✅/⚠️ Sessions API 连接
- ✅/⚠️ Phoenix L2 memory 写入
- ✅/⚠️ 知识图谱更新
- ✅/⚠️ 原子写入补丁
- ⚠️/🔴 LLM Provider（xfyun 500错误检测）
- ⚠️ 积压数量（如>20）
- ⚠️ UNPROCESSED会话积压（如有，应已标记为REALTIME_CAPTURED）
- ⚠️ 0消息REALTIME_CAPTURED会话（如有，应已清理）
```

## Cron报告前处理步骤（在生成报告前执行）

> **⛔ 执行顺序不可调换**：预检(步骤0) → 扫描(步骤1) → 报告(步骤2-7)。预检必须是第一个terminal调用。
> 如果先执行了扫描再补预检，DB状态已改变，预检结果失真。

0. **⛔ 预检（必须第一个执行！）**
   ```bash
   mkdir -p ~/.hermes/memory-steward/scripts/
   cp -f ~/.hermes/skills/phoenix/memory-steward/scripts/pre-scan-checks.sh ~/.hermes/memory-steward/scripts/
   chmod +x ~/.hermes/memory-steward/scripts/pre-scan-checks.sh
   bash ~/.hermes/memory-steward/scripts/pre-scan-checks.sh
   ```
   输出必须出现在报告"预检结果"段。

1. 运行扫描（⚠️ **推荐 `python3 memory_steward.py realtime`**——有stdout输出。不要用 `run_cron.sh`——它无stdout，需额外读cron.log）
2. **检查并解救UNPROCESSED会话**（重要！fetch_sessions窗口限制导致会话可能卡住）：
   ```sql
   -- 检查积压
   SELECT session_id, msg_count_at_process, title FROM session_state WHERE status = 'UNPROCESSED';
   -- 如有积压，标记为REALTIME_CAPTURED
   UPDATE session_state SET status = 'REALTIME_CAPTURED' WHERE status = 'UNPROCESSED';
   ```
3. **清理0消息REALTIME_CAPTURED会话**（重要！0消息会话卡在队列头部占用阶段2槽位，严重拖慢消化速度）：
   ```sql
   -- 检查0消息积压
   SELECT COUNT(*) FROM session_state WHERE status = 'REALTIME_CAPTURED' AND msg_count_at_process = 0;
   -- 清理：标记为BATCH_DIGESTED释放队列槽位
   UPDATE session_state SET status = 'BATCH_DIGESTED', notes = 'auto-skipped: 0 messages, API cannot retrieve'
   WHERE status = 'REALTIME_CAPTURED' AND msg_count_at_process = 0;
   ```
4. 收集系统统计（会话状态分布、记忆分类计数、L1/L2/KG状态）
5. **如果漏提取诊断显示 truly_missed > 0**，运行 `bash ~/.hermes/memory-steward/scripts/detect-missed-extractions.sh --verbose 2>&1 | head -60` 获取详细分类诊断（优先使用专用脚本而非手写SQL）。⚠️ verbose输出可能很长（30+行），建议用 `head -60` 截断。
6. **如果REALTIME_CAPTURED队列中有非cron会话**，查询队列详情并加入报告：
   ```sql
   SELECT session_id, msg_count_at_process, substr(title,1,50) FROM session_state WHERE status='REALTIME_CAPTURED';
   ```
7. 按下方格式组装报告

```sql
-- 会话状态分布
SELECT status, COUNT(*) FROM session_state GROUP BY status;

-- 活跃记忆总数及分类
SELECT category, COUNT(*) FROM memories WHERE status='active' GROUP BY category;

-- 墓碑记忆统计（注意：status值是'tombstone'不是'tombstoned'！）
SELECT COUNT(*) as tombstone_count FROM memories WHERE status='tombstone';

-- 最近新增记忆
SELECT id, content, source_type, category, importance, source_session_id
FROM memories WHERE status='active' ORDER BY created_at DESC LIMIT 10;

-- REALTIME_CAPTURED积压
SELECT COUNT(*) FROM session_state WHERE status = 'REALTIME_CAPTURED';
```

## 扩展诊断SQL（系统健康检查用）

```sql
-- 记忆分类+来源类型细分（含平均重要性）
SELECT category, source_type, COUNT(*) as cnt, ROUND(AVG(importance),1) as avg_imp
FROM memories WHERE status='active'
GROUP BY category, source_type ORDER BY cnt DESC;

-- 高产出会话TOP10
SELECT source_session_id, COUNT(*) as cnt, GROUP_CONCAT(DISTINCT category) as cats
FROM memories WHERE status='active'
GROUP BY source_session_id ORDER BY cnt DESC LIMIT 10;

-- 今日新增记忆统计（获取today_start_unix: python3 -c "import time,datetime; d=datetime.date.today(); print(int(time.mktime(datetime.datetime(d.year,d.month,d.day).timetuple())))"）
SELECT category, source_type, COUNT(*) as cnt, ROUND(AVG(importance),1) as avg_imp
FROM memories WHERE created_at > {today_start_unix}
GROUP BY category, source_type ORDER BY cnt DESC;

-- 异常会话（0条记忆或有备注，排除cron会话）
SELECT session_id, status, extracted_facts, notes
FROM session_state
WHERE last_processed_at > {today_start_unix}
  AND (notes IS NOT NULL OR extracted_facts = 0)
  AND session_id NOT LIKE 'cron_%'
ORDER BY last_processed_at DESC LIMIT 10;

-- 漏提取分类诊断（区分"计数器Bug"和"真正漏提取"，排除空会话和cron会话）
SELECT
  CASE WHEN (SELECT COUNT(*) FROM memories m WHERE m.source_session_id = s.session_id AND m.status='active') > 0
    THEN 'counter_bug' ELSE 'truly_missed' END as type,
  COUNT(*) as cnt
FROM session_state s
WHERE s.status IN ('BATCH_DIGESTED', 'REALTIME_CAPTURED')
  AND s.extracted_facts = 0
  AND s.session_id NOT LIKE 'cron_%'
  AND s.msg_count_at_process > 0
GROUP BY type;

-- 真正漏提取的会话详情（actual=0，排除空会话和cron会话）
SELECT s.session_id, substr(s.title,1,50), s.msg_count_at_process
FROM session_state s
WHERE s.status IN ('BATCH_DIGESTED', 'REALTIME_CAPTURED')
  AND s.extracted_facts = 0
  AND s.session_id NOT LIKE 'cron_%'
  AND s.msg_count_at_process > 0
  AND (SELECT COUNT(*) FROM memories m WHERE m.source_session_id = s.session_id AND m.status='active') = 0
ORDER BY s.last_processed_at DESC LIMIT 10;
```

## Cron报告漏提取会话详情段（建议加入报告）

当 truly_missed > 0 时，在报告"健康状态"后追加漏提取会话TOP列表，便于判断是否需要手动补救：

```sql
-- 漏提取会话TOP5（按消息数倒序，消息越多漏提取损失越大）
SELECT s.session_id, s.msg_count_at_process, substr(s.title,1,50) as title, s.status
FROM session_state s
WHERE s.status IN ('BATCH_DIGESTED', 'REALTIME_CAPTURED')
  AND s.extracted_facts = 0
  AND s.session_id NOT LIKE 'cron_%'
  AND s.msg_count_at_process > 0
  AND (SELECT COUNT(*) FROM memories m WHERE m.source_session_id = s.session_id AND m.status='active') = 0
ORDER BY s.msg_count_at_process DESC LIMIT 5;
```

报告格式：
```
### 漏提取会话TOP5
| 会话ID | 消息数 | 标题 |
|--------|--------|------|
| {session_id} | {msg_count} | {title} |

> 💡 **建议**：truly_missed={N}，{action_recommendation}
```

**action_recommendation 文案模板**（按truly_missed数量分级）：
- `truly_missed < 5`：→ "低优先级，日常batch可自然消化"
- `truly_missed 5-20`：→ "建议下次batch时补救，或运行 `scripts/detect-missed-extractions.sh --reset`"
- `truly_missed > 20`：→ "高优先级！建议立即运行 `detect-missed-extractions.sh --reset` + `python3 memory_steward.py batch` 补救"

详见SKILL.md"漏提取补救决策流程"章节。

## Phoenix模型路由性能检查

```bash
# 模型延迟对比（用变量提取避免f-string引号转义问题）
python3 -c "
import json,statistics
with open('/home/simon/.hermes/phoenix/data/evolution.json') as f:
    d=json.load(f)
mp=d.get('model_performance',{})
for model,perf in mp.items():
    lats=perf.get('latencies',[])
    succ=perf.get('successes',0)
    fail=perf.get('failures',0)
    avg=statistics.mean(lats) if lats else 0
    med=statistics.median(lats) if lats else 0
    print(f'{model}: calls={succ+fail} avg={avg:.1f}s med={med:.1f}s fail={fail}')
"
```

## 知识图谱状态检查

```bash
# KG实体和关系数（用变量提取避免f-string引号转义问题）
python3 -c "
import json
with open('/home/simon/.hermes/phoenix/data/self_wiring_kg.json') as f:
    d = json.load(f)
ents=[e for e in d.get('entities',[]) if isinstance(e,dict)]
rels=d.get('relations',[])
print(f'Entities: {len(ents)}, Relations: {len(rels)}')
for e in ents[-5:]:
    name=e.get('name','?')
    typ=e.get('type','?')
    mc=e.get('mention_count',0)
    print(f'  - {name} ({typ}) mentions={mc}')
"
```

## Python-c内嵌SQL引号陷阱

cron agent通过terminal执行 `python3 -c '...'` 时，SQL字符串中的单引号会与shell外层单引号冲突，导致 `sqlite3.OperationalError: near "AND": syntax error` 等诡异报错。

**错误写法**（shell单引号内含SQL单引号）：
```bash
python3 -c '
import sqlite3
db = sqlite3.connect("data/steward.db")
# 这行SQL中的单引号会截断shell字符串！
c.execute("SELECT * FROM t WHERE status = '\''UNPROCESSED'\''")
'
```

**正确写法1**（SQL用双引号，SQLite也接受双引号字符串）：
```bash
python3 -c '
import sqlite3
db = sqlite3.connect("data/steward.db")
c = db.cursor()
c.execute("SELECT * FROM t WHERE status = \"UNPROCESSED\"")
'
```

**正确写法2**（用sqlite3 CLI替代python3 -c，避免引号嵌套）：
```bash
sqlite3 ~/.hermes/memory-steward/data/steward.db "SELECT status, COUNT(*) FROM session_state GROUP BY status"
```

**正确写法3**（Python脚本文件，彻底避免shell引号问题）：
```bash
cd ~/.hermes/memory-steward && python3 -c '
import sqlite3
db = sqlite3.connect("data/steward.db")
c = db.cursor()
for row in c.execute("SELECT status, COUNT(*) FROM session_state GROUP BY status"):
    print(row)
'
```

**经验法则**：**优先用 `sqlite3` CLI**（方式2）执行SQL查询，简单可靠无引号陷阱。仅当需要Python后处理（JSON解析、Counter统计等）时才用 `python3 -c`（方式1/3），且SQL字符串常量必须用双引号（`"UNPROCESSED"` 而非 `'UNPROCESSED'`）。

**正确写法4**（临时脚本文件——最可靠，适合f-string/复杂逻辑）：当Python代码含f-string、嵌套引号、或复杂逻辑时，写临时脚本比`python3 -c`更可靠：
```bash
cat > /tmp/ms_check.py << 'PYEOF'
import json
with open("/home/simon/.hermes/phoenix/data/memory/facts.json") as f:
    d = json.load(f)
print("L1 facts:", len(d.get("facts", [])))
PYEOF
python3 /tmp/ms_check.py
```
- heredoc `<< 'PYEOF'`（单引号禁止变量展开）确保Python代码原样写入
- 无shell引号转义负担，f-string的`{}`不会被bash解释
- 适合cron agent中需要Python后处理的场景（JSON解析、Counter统计、重复率计算等）

**⚠️ heredoc脚本中的f-string引号陷阱**：heredoc虽然避免了shell引号冲突，但Python代码本身的引号仍需正确闭合。常见错误：f-string中缺少闭合引号（如 `print(f"Entities: {len(ents)}, Relations: {len(rels)` — 缺少结尾 `")`），导致 `SyntaxError: unterminated f-string literal`。heredoc不会帮你检查Python语法——写完脚本后应先 `python3 /tmp/script.py` 验证无语法错误再用于cron流程。

## L1 facts.json重复率检查

**⚠️ 必须只统计active事实的重复率**（SKILL.md pitfall明确要求）。包含tombstone会虚高重复率（tombstone事实与active事实内容可能相同但status不同）。

```bash
# 检查L1事实重复率（仅active事实，与SKILL.md口径一致）
cat > /tmp/ms_repeat_check.py << 'PYEOF'
import json
from collections import Counter
with open("/home/simon/.hermes/phoenix/data/memory/facts.json") as f:
    d = json.load(f)
facts = d.get("facts", [])
active = [f for f in facts if isinstance(f, dict) and f.get("status") == "active"]
active_contents = [f.get("content", f.get("fact", "")) for f in active]
dupes = {k: v for k, v in Counter(active_contents).items() if v > 1}
active_extra = sum(v - 1 for v in Counter(active_contents).values() if v > 1)
rate = active_extra / len(active_contents) * 100 if active_contents else 0
print(f"L1重复率(active-only): {rate:.1f}% ({active_extra}条重复/{len(active_contents)}条active)")
for content, cnt in sorted(dupes.items(), key=lambda x: -x[1])[:3]:
    print(f"  [{cnt}x] {content[:80]}")
PYEOF
python3 /tmp/ms_repeat_check.py
```

报告格式（加入"系统总览"表）：
```
| L1重复率 | N% (N条重复/N条active) |
```

## L1 facts.json与DB漂移检查

**⚠️ drift必须基于active条目计算**：facts.json包含tombstone条目（127+条），而DB memories表中tombstone仅1条。如果用 `DB active - facts.json total` 计算drift，会得到负值（如-127），这是tombstone不对称导致的，不是真正的漂移。**正确计算**：`DB active - L1 active`，两者都只计active条目。

```bash
# 对比DB memories表与facts.json active条目数，检测漂移
cat > /tmp/ms_drift_check.py << 'PYEOF'
import json, sqlite3
conn = sqlite3.connect("/home/simon/.hermes/memory-steward/data/steward.db")
cur = conn.cursor()
cur.execute("SELECT COUNT(*) FROM memories WHERE status='active'")
db_count = cur.fetchone()[0]
with open("/home/simon/.hermes/phoenix/data/memory/facts.json") as f:
    d = json.load(f)
facts = d.get("facts", [])
facts_active = [f for f in facts if isinstance(f, dict) and f.get("status") == "active"]
facts_tomb = [f for f in facts if isinstance(f, dict) and f.get("status") in ("tombstone", "tombstoned")]
drift = db_count - len(facts_active)
print(f"DB active: {db_count}, L1 active: {len(facts_active)}, L1 tombstone: {len(facts_tomb)}, L1 total: {len(facts)}")
print(f"Active drift: {drift}")
if drift > 0:
    db_timestamps = set()
    cur.execute("SELECT timestamp_unix FROM memories WHERE status='active'")
    for row in cur.fetchall():
        db_timestamps.add(row[0])
    facts_timestamps = set(f.get("timestamp") for f in facts_active if isinstance(f, dict))
    missing = db_timestamps - facts_timestamps
    print(f"Missing timestamps: {len(missing)} (of {len(db_timestamps)} DB entries)")
conn.close()
PYEOF
python3 /tmp/ms_drift_check.py
```

报告格式（加入"系统总览"表）：
```
| DB↔facts.json漂移 | N条 (DB active:N / L1 active:N / L1 tombstone:N) |
```

漂移分级：
- drift ≤ 10：✅ 正常（写入时序差异）
- drift 11-50：⚠️ 建议增量补写
- drift > 50：🔴 建议全量同步

## 数据获取命令

```bash
# Phoenix L1 facts统计（主写入目标）— 注意：L1字段名是`content`（防御性写法兼容旧`fact`）！
# 包含tombstone计数（L1与DB墓碑数可能差异很大——L1保留tombstone事实，DB可能仅1条）
python3 -c "
import json
with open('/home/simon/.hermes/phoenix/data/memory/facts.json') as f:
    d = json.load(f)
facts = d.get('facts', [])
corrections = d.get('corrections', [])
tombstoned = [f for f in facts if isinstance(f, dict) and f.get('status') in ('tombstone', 'tombstoned')]
print(f'L1 facts: {len(facts)}, corrections: {len(corrections)}, tombstone: {len(tombstoned)}')
for f in facts[-5:]:
    cat = f.get('category','?')
    imp = f.get('importance','?')
    fact_text = f.get('content', f.get('fact',''))[:80]
    print(f'  [{cat}] imp={imp} | {fact_text}')
"

# Phoenix L2 memory分类统计
python3 -c "
import json
with open('/home/simon/.hermes/phoenix/data/memory_l2.json') as f:
    d = json.load(f)
for cat, items in d.items():
    if isinstance(items, list):
        print(f'{cat}: {len(items)} items')
"

# 知识图谱实体（避免f-string内嵌引号转义问题，用变量提取）
python3 -c "
import json
with open('/home/simon/.hermes/phoenix/data/self_wiring_kg.json') as f:
    d = json.load(f)
entities = [e for e in d.get('entities', []) if isinstance(e, dict)]
rels = d.get('relations', [])
print(f'Entities: {len(entities)}, Relations: {len(rels)}')
for e in entities[-5:]:
    name = e.get('name','?')
    typ = e.get('type','?')
    mc = e.get('mention_count',0)
    print(f'  - {name} ({typ}) mentions={mc}')
"
```
