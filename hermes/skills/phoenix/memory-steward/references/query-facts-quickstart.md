# 查询 facts.json 前必读

## ⛔ 铁律：先读本文档再写查询代码

facts.json 的路径、顶层结构、字段名都有坑，不看文档必踩。2026-05-14 实测：agent凭记忆猜测，连犯3个错误（路径错、当list解析、字段名错）。2026-05-15 实测：agent跳过本文档直接查询steward.db，连犯4错（查`sessions`表不存在→查`is_active`列不存在→把`data['facts']`当dict遍历→用`fact_key`字段不存在）。**每次查询前必须先读本文档，没有例外。**

## ⛔ Cron Agent 铁律：不要为报告写临时Python查询

`run_cron.sh` 的预检输出已包含所有报告所需数据（facts.json active/tomb数、drift值、REALTIME_CAPTURED队列、truly_missed数）。直接从输出中提取即可，**不要**写 `python3 -c "..."` 去查 facts.json 或 steward.db。

历史证明：每次凭记忆写内联Python查询都会踩坑。2026-05-14实测连犯3错（路径错、当list解析、字段名错）。2026-05-15实测连犯4错（查`sessions`表不存在→查`is_active`列不存在→把`data['facts']`当dict遍历→用`fact_key`字段不存在）。**2026-05-16实测再次犯4错**（路径错`data/facts.json`→类型错当dict遍历→表名错`sessions`→列名错`updated_at`）。**2026-05-16b实测又犯4错**（路径错缺`memory/`子目录→类型错`data`当list→表名错`sessions`→字段名错`extracted_at`/`fact`）。**2026-05-17实测又犯3错**（表名`sessions`→`session_state`→列名`tombstone`→`status`→字段名`fact`→`content`）。如需额外查询，**必须先读本文档**，然后用 `sqlite3` CLI（不是内联Python）。steward.db完整schema见 `references/steward-db-schema.md`。

## ⚠️ terminal() 中运行多行 Python 的正确方法

heredoc (`<< 'EOF'`) 和含嵌入引号的 `python3 -c` 脚本在 `terminal()` 中会因引号转义失败（`SyntaxError: unterminated string literal`）。**不要反复尝试 heredoc/转义**，正确做法：

```python
# 1. 用 write_file() 写到临时文件
write_file(path="/tmp/check_facts.py", content="""import json, os
d = json.load(open(os.path.expanduser("~/.hermes/phoenix/data/memory/facts.json")))
facts = d['facts']
active = [f for f in facts if f.get("status") == "active"]
print(f"Active: {len(active)}")
""")

# 2. 用 terminal() 执行
terminal("python3 /tmp/check_facts.py")
```

## 正确路径

```
~/.hermes/phoenix/data/memory/facts.json
```

❌ 不是 `~/.hermes/memory-steward/data/facts.json`
❌ 不是 `~/.hermes/phoenix/data/facts.json`（缺 `memory/` 子目录）

## 顶层结构

```python
data = json.load(f)  # 返回 dict，不是 list！
facts = data['facts']  # 必须取 'facts' 锵
```

❌ 不能直接 `for f in data`（遍历dict得到字符串key，`.get()` 报错）
❌ 不能 `data[0]`（dict不支持整数索引）

## 关键字段名

| 用途 | 正确字段名 | 常见错误 |
|------|-----------|---------|
| 事实正文 | `content` | ❌ `fact_text`, `fact`, `text` |
| 时间戳 | `timestamp` | ❌ `timestamp_unix`（那是steward.db的列名）, ❌ `updated_at`（不存在）, ❌ `captured_at`（不存在，steward.db用`created_at`） |
| 人类时间 | `timestamp_human` | ⚠️ 用这个做显示格式化，不要对 `timestamp`（float）做字符串切片 |
| 状态 | `status` | 可能不存在（默认active）。⚠️ 墓碑状态在 facts.json 中是 `'tomb'`（不是 `'tombstoned'`！steward.db 中是 `'tombstone'`，三者不同） |
| 重要性 | `importance` | 整数1-10，不是float |

## 一键查询模板

```python
import json
with open('/home/simon/.hermes/phoenix/data/memory/facts.json') as f:
    data = json.load(f)
facts = data['facts']
active = [f for f in facts if f.get('status', 'active') == 'active']
recent = sorted(active, key=lambda x: x.get('timestamp', 0), reverse=True)[:10]
for f in recent:
    print(f"[{f.get('timestamp_human','')}] {f.get('category','?')}: {f.get('content','')[:80]}")
```
