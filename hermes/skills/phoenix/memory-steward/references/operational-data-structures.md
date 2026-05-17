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
⚠️ 136个0消息BATCH_DIGESTED    → 可能API有内容但被标0消息，需检查
✅ REALTIME_CAPTURED队列为空   → 正常
📊 facts.json: OK:1721active   → L1层健康
📊 L1/DB漂移: drift=0         → facts.json与steward.db一致
⚠️ truly_missed: 109个        → 可运行 detect-missed-extractions.sh --reset 补救
```

## Cron会话特征

Cron会话（`cron_` 前缀）通常无用户决策/偏好可提取，扫描结果为0条记忆是正常的。
有价值记忆主要来自 `cli` 和 `telegram` 来源的会话。
