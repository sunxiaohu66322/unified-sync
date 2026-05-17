# 鲁班工作日志API

## 文件位置

`/home/simon/.hermes/luban/work_log.py`

## 存储格式

### activity.jsonl（JSONL追加，线程安全）
每行一个JSON对象，不同事件类型有不同字段：

**任务执行事件**：
```json
{
  "ts": "2026-05-06T17:37:45.739907",
  "ts_unix": 1778060265.7399137,
  "task_type": "write_code",
  "desc": "任务描述（脱敏后，最多200字）",
  "source": "hermes|cli|skill|auto_route",
  "success": true,
  "latency": 0.5,
  "cost": 0.0,
  "model": "sonnet",
  "workdir": "/path/to/project",
  "result": "结果摘要（最多200字）",
  "error": "",
  "depth": 0,
  "sync_fallback": false
}
```

**激活状态事件**：
```json
{
  "ts": "2026-05-06T17:37:45.739686",
  "ts_unix": 1778060265.7397041,
  "event": "activation",
  "status": "available|unavailable|degraded|activated|deactivated",
  "detail": "补充信息"
}
```

**健康检查事件**：
```json
{
  "ts": "2026-05-06T17:37:45.739686",
  "ts_unix": 1778060265.7397041,
  "event": "health_check",
  "available": true,
  "claude_version": "1.0.0",
  "depth_current": 0,
  "depth_max": 1,
  "teams_enabled": false,
  "extra": {}
}
```

### sessions.json（会话级摘要，最近50个）
```json
[
  {
    "session_id": "abc123",
    "ts": "2026-05-06T17:37:45",
    "ts_unix": 1778060265,
    "tasks_completed": 3,
    "tasks_failed": 1,
    "total_latency": 12.5,
    "total_cost": 0.05,
    "key_outputs": ["output1", "output2"],
    "context": "上下文描述"
  }
]
```

### health.json（健康检查历史，最近20次）

## 公开接口

### 写入接口

```python
from work_log import log_activity, log_activation, log_health, save_session_summary

# 记录任务执行
log_activity(
    task_type="write_code",       # write_code/scan_codebase/review_code/execute_shell/run_team
    description="写一个用户服务",
    source="hermes",              # hermes/cli/skill/auto_route
    success=True,
    latency_sec=2.5,
    cost_usd=0.01,
    model="sonnet",
    workdir="/path/to/project",
    result_summary="创建了user_service.py",
    error="",
    depth=0,
    sync_fallback=False,
)

# 记录激活状态
log_activation("available", "鲁班系统初始化")

# 记录健康检查
log_health(available=True, claude_version="1.0.0", depth_current=0, depth_max=1)

# 保存会话摘要
save_session_summary(
    session_id="abc123",
    tasks_completed=3,
    tasks_failed=1,
    total_latency=12.5,
    total_cost=0.05,
    key_outputs=["创建了user_service.py", "修复了auth.py"],
    context="用户服务开发",
)
```

### 查询接口

```python
from work_log import get_recent_activity, get_recent_sessions, get_health_history, get_stats

# 获取最近活动
activities = get_recent_activity(limit=20)

# 获取最近会话
sessions = get_recent_sessions(limit=10)

# 获取健康检查历史
history = get_health_history(limit=10)

# 获取统计摘要
stats = get_stats()
# 返回: {
#   "total_activities": 10,
#   "successes": 8,
#   "failures": 2,
#   "success_rate": 0.8,
#   "total_latency": 25.0,
#   "total_cost": 0.05,
#   "by_type": {"write_code": {"count": 5, "success": 4, "fail": 1}, ...},
#   "sessions_count": 3,
# }
```

## CLI查询

```bash
# 统计摘要
python3 ~/.hermes/luban/luban.py --format json log stats

# 最近活动
python3 ~/.hermes/luban/luban.py --format json log activity -n 20

# 最近会话
python3 ~/.hermes/luban/luban.py --format json log sessions -n 10
```

## 线程安全

所有写入操作通过`threading.Lock()`保护，支持多线程并发写入。JSONL追加格式保证不会互相覆盖。
