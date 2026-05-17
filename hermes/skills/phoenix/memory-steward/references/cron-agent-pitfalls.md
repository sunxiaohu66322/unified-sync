# Cron Agent 反面教材：内联Python查询必踩坑

## 2026-05-16 实测案例

Cron agent 执行 `run_cron.sh realtime` 后，无视 `references/query-facts-quickstart.md` 中的铁律，连写4个 `python3 -c` 查询，犯4错：

1. **路径错**：先查 `~/.hermes/memory-steward/data/facts.json` → FileNotFoundError。正确路径是 `~/.hermes/phoenix/data/memory/facts.json`
2. **类型错**：`json.load()` 返回 dict，直接遍历得到字符串key，`.get()` 报 `AttributeError: 'str' object has no attribute 'get'`。必须 `data['facts']` 取列表
3. **表名错**：查询 `sessions` 表 → `OperationalError: no such table: sessions`。正确表名是 `session_state`
4. **列名错**：查询 `updated_at` 列 → `OperationalError: no such column: updated_at`。正确列名是 `last_processed_at`

## 铁律重申

⛔ **Cron Agent 不要为报告写额外Python查询** — `run_cron.sh` 预检输出已包含所有报告所需数据（facts.json active/tomb数、drift值、REALTIME_CAPTURED队列、truly_missed数）。直接从输出中提取即可。

如需额外查询，必须：
1. 先读 `references/query-facts-quickstart.md` 和 `references/data-files.md`
2. 用 `sqlite3` CLI（不是内联Python）
3. 或用 write_file 写临时 .py 脚本再执行
