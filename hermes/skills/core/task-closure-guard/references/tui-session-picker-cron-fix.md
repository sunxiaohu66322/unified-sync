# TUI Session Picker — Cron会话隐藏修复

## 问题

Hermes TUI（`hermes --tui`）的会话选择器（SessionPicker，`/sessions` 命令）显示了所有来源的会话，包括：

- `source="cli"` — 用户交互会话（✅ 真正对话）
- `source="cron"` — 定时任务后台会话（❌ 应隐藏）
- `source="api_server"` — API会话
- `source="tool"` — 子agent会话（已被deny-list排除）

Cron会话的特征：
- ID格式：`cron_<hash>_<YYYYMMDD_HHMMSS>`
- 标题：大多数为 `(no title)` 或 `Memory Steward实时扫描` 等后台任务名
- 消息数：大多数 0-3 条（不是真正的对话）
- 图标：时钟图标（表示定时任务）

**用户痛点**：1162个cron会话混在列表里，干扰真正的对话管理。需要隐藏cron会话，只显示用户参与的真实对话。

## 根因

`tui_gateway/server.py` 的 `session.list` RPC 和 `session.most_recent` RPC 的 deny-list 只排除了 `source="tool"`，没有排除 `source="cron"`。

```python
# 修复前
deny = frozenset({"tool"})  # 只排除tool

# 修复后
deny = frozenset({"tool", "cron"})  # 同时排除tool和cron
```

## 修复位置

文件：`~/.hermes/hermes-agent/tui_gateway/server.py`

两处需要修改：

1. **`session.list` RPC**（第1983行）— 会话列表查询
2. **`session.most_recent` RPC**（第2034行）— 最近会话查询（用于TUI自动恢复）

## 修复步骤

```bash
# 1. 备份
cp ~/.hermes/hermes-agent/tui_gateway/server.py ~/.hermes/hermes-agent/tui_gateway/server.py.bak

# 2. 修改两处 deny frozenset
# 第1983行和第2034行：
# 旧: deny = frozenset({"tool"})
# 新: deny = frozenset({"tool", "cron"})

# 3. 重启TUI使修改生效
# 下次启动 herems --tui 时自动使用新代码
```

## 验证方法

```python
# 验证前：SQLite中cron会话数量
python3 -c "
import sqlite3
db = sqlite3.connect('/home/simon/.hermes/state.db')
rows = db.execute('SELECT DISTINCT source, COUNT(*) FROM sessions GROUP BY source ORDER BY COUNT(*) DESC').fetchall()
for r in rows:
    print(f'  {r[0] or \"(null)\"}: {r[1]}')
"

# 预期输出应包含: cron: 1162, cli: 666, api_server: 50

# 验证后：TUI /sessions 只显示 cli + api_server，不显示 cron
# 打开 hermes --tui，输入 /sessions，检查列表是否还有时钟图标条目
```

## 数据库中的会话来源分布（2026-05-09）

| source | 数量 | 说明 |
|--------|------|------|
| cron | 1162 | 后台定时任务，应隐藏 |
| cli | 666 | 用户交互会话，正常显示 |
| api_server | 50 | API会话，正常显示 |
| tool | 0 | 子agent会话，已被排除 |

## 生效方式

tui_gateway 是 TUI Ink 应用的子进程（通过 `python -m tui_gateway.entry` 启动）。修改代码后需要**重新打开 TUI**（`hermes --tui`）才能加载新代码。

**不需要重启 gateway 进程**，因为 tui_gateway 运行在 TUI 进程内部，不在 gateway 进程中。
