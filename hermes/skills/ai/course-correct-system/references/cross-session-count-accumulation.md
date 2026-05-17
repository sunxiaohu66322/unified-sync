# 跨Session计数累积Bug模式

## 模式描述

当plugin使用持久化文件（如`global_counts.json`）存储计数器，并在`on_session_start`时恢复计数，容易出现**跨session累积**问题：新session继承了所有历史session的计数总和，导致假报警。

## 已发生实例

### 2026-05-11: course-correct 10978次假超预算

**现象**：新session启动后立即报告"工具调用10978次，超预算300次"，每次工具调用都弹窗。

**根因**：`_load_counts()`从`global_counts.json`恢复计数时：
- 旧格式全局`call_count`字段跨session累积（每个session结束时写入总数，新session启动时读取）
- 同名session_id（如cronjob前缀相同）会继承历史脏数据
- 实际JSONL只有38行记录，但计数文件存了10978

**修复**：三层安全检查（在`_load_counts()`中）：
```python
# 1. JSONL文件不存在 → 不恢复（全新session）
if not jsonl_path.exists():
    return 0

# 2. JSONL文件超过1小时未写入 → 不恢复（旧session）
if time.time() - jsonl_path.stat().st_mtime > 3600:
    return 0

# 3. 恢复的计数 > JSONL行数+10 → 不恢复（异常计数）
jsonl_lines = sum(1 for _ in open(jsonl_path))
if saved_count > jsonl_lines + 10:
    return 0
```

## 通用防御模式

任何跨session持久化计数的plugin都应遵循：

1. **恢复前验证** — 永远不要无条件信任持久化的计数，必须与实际记录交叉验证
2. **Session隔离** — 计数应按session_id隔离，不同session的计数不应叠加
3. **过期清理** — 超过一定时间的计数数据应自动清理，避免无限累积
4. **上限保护** — 恢复的计数超过合理范围时，强制重置为0

## 伴随修复

| 问题 | 修复 |
|------|------|
| 通知冷却只在内存中，进程重启后失效 | 改为文件级持久化（`.notify_cooldown_*`文件） |
| 冷却时间60秒太短 | 延长到5分钟 |
| metrics文件无限膨胀（19MB/2566个） | `_ensure_dirs()`时自动清理3天以上旧文件 |
| notify-send弹窗骚扰 | 彻底禁用，只写日志+文件 |

## 验证脚本

```python
import json, time, tempfile, pathlib

# 测试1: 新session计数应为0
# 测试2: 旧session(无JSONL)计数应为0  
# 测试3: 旧session(JSONL>1h)计数应为0
# 测试4: 计数异常(saved=500 > jsonl=1)计数应为0
```
