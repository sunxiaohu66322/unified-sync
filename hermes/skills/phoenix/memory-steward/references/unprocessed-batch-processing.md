# UNPROCESSED 会话批处理

## 问题根源

`realtime_scan()` 从 state.db 查询时使用 `LIMIT 500 ORDER BY started_at DESC`，只看最近的500个已结束会话。当 `detect-missed-extractions.sh --reset` 将大量旧会话重置为 UNPROCESSED 后，这些会话排在查询结果之外，永远不会被 realtime_scan 发现。

## 解决方案（已合入代码）

`batch_digest()` 在处理完 REALTIME_CAPTURED 会话后，增加 UNPROCESSED 会话处理：

1. 查询 `steward.db` 中 `status='UNPROCESSED'` 的会话，按 `started_at ASC` 排序，每轮最多50个
2. 对每个会话，检查 `state.db` 中的 `ended_at`：
   - **无 ended_at** → 会话仍在活跃，跳过
   - **不在 state.db** → 标记为 BATCH_DIGESTED 跳过
   - **msg_count < SHORT_SESSION_THRESHOLD 且无工具调用** → 短对话，标记 BATCH_DIGESTED 跳过
   - **否则** → 获取消息，调用 LLM 提取记忆，标记为 BATCH_DIGESTED

## 消化积压的操作

```bash
# 确保环境变量加载
cd ~/.hermes/memory-steward && bash -c '
set -a
source ~/.hermes/.env
set +a
python3 memory_steward.py batch
'
```

每轮处理50个UNPROCESSED会话。如果积压>50个，需连续运行多轮。活跃会话（无ended_at）会被自动跳过，等它们结束后下次批处理会处理。

## 2026-05-16 实测数据

- 初始积压：328个UNPROCESSED会话
- 4轮批处理结果：51个提取记忆，1个短对话跳过，276个活跃跳过
- 新增记忆：61条
- 剩余276个全部为活跃会话（无ended_at），等结束后自动处理

## 2026-05-17 冷启动验证实测数据

- 背景：声称"4415/4415=100%完成"，但实际发现553个未处理会话
- 使用 `run_cold_start(50)` 逐批消化，12批次完成
- 结果：30条新记忆，0个遗留
- 大量cron短会话（6-9条消息）无记忆价值，但6个用户会话提取了记忆
- **关键发现**：`run_cold_start()` 与 `batch_digest()` 是不同路径——cold_start直接从state.db/steward.db扫描UNPROCESSED，不依赖realtime_scan的LIMIT 500窗口

### 批次详情

| 批次 | 剩余未处理 | 本批提取记忆 |
|------|-----------|-------------|
| 1 | 553→503 | 25条 |
| 2 | 503→453 | 1条 |
| 3 | 453→403 | 0条 |
| 4 | 403→353 | 1条 |
| 5 | 353→303 | 2条 |
| 6-9 | 303→103 | 0条 |
| 10 | 103→53 | 1条 |
| 11-12 | 53→0 | 0条 |

### 冷启动循环脚本（cron agent可用）

当积压>50时，单次 `run_cold_start(50)` 不够，需循环调用直到0：

```bash
cd ~/.hermes/memory-steward && python3 -c "
import os
with open(os.path.expanduser('~/.hermes/.env')) as f:
    for line in f:
        line = line.strip()
        if line and not line.startswith('#') and '=' in line:
            key, _, val = line.partition('=')
            os.environ[key.strip()] = val.strip()
import memory_steward
memory_steward.HERMES_API = 'http://127.0.0.1:19999/api/sessions'
while True:
    remaining = memory_steward.run_cold_start(50)
    if remaining == 0:
        break
"
```

> ⚠️ 注意：`run_cold_start()` 返回值需确认是否返回剩余数量。如不返回，需查日志中"发现N个未处理"判断。

## 关键代码位置

- `batch_digest()` UNPROCESSED处理块：约第1163-1271行
- `realtime_scan()` LIMIT 500限制：第856行
- `detect-missed-extractions.sh --reset`：重置BATCH_DIGESTED为UNPROCESSED

## 注意事项

- 批处理每轮50个会话上限，避免超时
- 活跃会话（无ended_at）占UNPROCESSED的大多数，这是正常的
- `run_cron.sh` 通过 `source ~/.hermes/.env` 加载 DEEPSEEK_API_KEY，确保LLM调用正常
