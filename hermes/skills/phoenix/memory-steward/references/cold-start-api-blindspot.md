# Cold Start API盲区问题

## 问题

Hermes Sessions API(9119端口)仅返回452个会话（无cron类），但state.db有4415个会话。
cold_start默认走API，导致约1645个历史会话（1333个cron + 312个用户）无法被处理。

## 影响

- API返回的452个会话全部已处理（steward.db中已有）
- cold_start通过API运行时"发现0个未处理"，实际有1645个未处理在state.db中
- cron会话（端口检测/督工续跑）记忆密度低，用户会话密度高

## 解决方案

运行cold_start时强制HERMES_API指向死端口，触发SQLite回退：

```python
import os
# 加载.env中的API密钥
with open(os.path.expanduser("~/.hermes/.env")) as f:
    for line in f:
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, val = line.partition("=")
            os.environ[key.strip()] = val.strip()

import memory_steward
memory_steward.HERMES_API = "http://127.0.0.1:19999/api/sessions"
memory_steward.run_cold_start(50)
```

## ✅ 冷启动完成（2026-05-14）

- 总会话: 4415
- 已处理: 4415 (100%)
- 总记忆: 2070
- 剩余未处理: 0
- 完成日期: 2026-05-14

## 冷启动后验证与空会话清理

冷启动完成后，`run_cold_start()` 可能持续报告"发现N个未处理会话"但提取0条记忆。原因：新产生的空会话（cron会话、0消息CLI会话）未被标记为已处理，每次扫描都重新发现。

**诊断**：对比 state.db 和 steward.db 的 session ID 差集：

```python
import sqlite3
from pathlib import Path

state_conn = sqlite3.connect(str(Path.home() / '.hermes' / 'state.db'))
steward_conn = sqlite3.connect(str(Path.home() / '.hermes' / 'memory-steward' / 'data' / 'steward.db'))

all_ids = set(r[0] for r in state_conn.execute('SELECT id FROM sessions').fetchall())
processed_ids = set(r[0] for r in steward_conn.execute('SELECT session_id FROM session_state').fetchall())
unprocessed = all_ids - processed_ids
```

**修复**：将空会话批量标记为 `BATCH_DIGESTED`：

```python
for sid in unprocessed:
    row = state_conn.execute('SELECT id, title, source, model, message_count, started_at FROM sessions WHERE id=?', (sid,)).fetchone()
    if not row: continue
    sid, title, source, model, msg_count, started_at = row
    steward_conn.execute('''
        INSERT OR IGNORE INTO session_state 
        (session_id, status, msg_count_at_process, source, model, title, started_at, last_active, first_scanned_at, last_processed_at, extracted_facts)
        VALUES (?, 'BATCH_DIGESTED', ?, ?, ?, ?, ?, ?, strftime('%s','now')*1.0, strftime('%s','now')*1.0, 0)
    ''', (sid, msg_count or 0, source, model, title, started_at, started_at))
steward_conn.commit()
```

**2026-05-16 实测**：86个空会话（46 cron + 40 zero-msg CLI）手动标记后，steward.db 达到 5181/5181 = 100%。同日后续：`detect-missed-extractions.sh --reset` 重置344个漏提取会话为UNPROCESSED，`batch_digest()` 新增UNPROCESSED处理逻辑后消化了51个（提取61条记忆），剩余276个为活跃会话。

**⚠️ 已知缺陷**：`run_cold_start()` 不会自动将0记忆会话标记为已处理，需手动补标记或改进代码。`batch_digest()` 已内置UNPROCESSED处理（见 `references/unprocessed-batch-processing.md`）。
