# 扫描后验证指南

阶段2提取记忆后，务必验证提取结果。**不要只看日志输出**——日志说"3条记忆"但实际写入可能有差异。

## 验证命令（二选一，推荐DB查询）

### 方式1：查 steward.db（主存储，最权威）

```python
import sqlite3
conn = sqlite3.connect('/home/simon/.hermes/memory-steward/data/steward.db')
c = conn.execute('SELECT id, category, content, source_session_id FROM memories WHERE source_session_id LIKE "%<SESSION_ID>%" AND status="active" ORDER BY id DESC')
for r in c.fetchall():
    print(f'#{r[0]} [{r[1]}] {r[2][:120]}  (src={r[3]})')
conn.close()
```

### 方式2：查 facts.json（L1副本）

```python
import json
with open('/home/simon/.hermes/phoenix/data/memory/facts.json') as f:
    data = json.load(f)
matching = [f for f in data['facts'] if '<SESSION_ID>' in str(f.get('source_session_id',''))]
for f in sorted(matching, key=lambda x: x.get('timestamp', 0), reverse=True):
    print(f'[{f.get("category")}] {f.get("content","")[:120]}')
```

## 已知陷阱

1. **排序必须用 `timestamp`（Unix float），不要用 `created_at`**：facts.json 中 `created_at` 字段在部分记录上缺失（为None/缺失），排序会失效。`timestamp` 始终存在且为 float，排序可靠。详见 `references/facts-json-structure.md` 踩坑#3。

2. **session_state.extracted_facts 可能不准**：该字段有时不更新（显示0但实际有提取），以 memories 表实际记录为准。例如 2026-05-13 会话 `20260513_200714_329cc4` 的 extracted_facts=0 但 memories 表实际有3条记录（#1941-#1943）。

3. **session_id 匹配用 LIKE**：steward.db 中 session_id 可能带后缀（如 `_329cc4`），用精确匹配会漏掉。用 `LIKE '%<短ID>%'` 更安全。

4. **facts.json 路径含 memory/ 子目录**：正确路径是 `~/.hermes/phoenix/data/memory/facts.json`，不是 `~/.hermes/phoenix/data/facts.json`。
