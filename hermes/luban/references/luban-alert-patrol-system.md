# 鲁班日志告警+6h巡检系统

## 2026-05-13 实施

### 告警机制 (luban_logger.py)

五类事件触发告警检测：
- `sdk_fail` — SDK调用失败
- `fallback` — 降级事件
- `cb_open` — 熔断器打开
- `memory` — 内存超限
- `bypass` — 绕过守卫

连续3次告警事件 → 自动写入 `~/.hermes/logs/luban-alerts.jsonl`

**关键bug修复**：`_alert_lock`从`threading.Lock()`改为`threading.RLock()`
- `_check_alert()`拿锁后调用`log_alert()`，`log_alert()`也拿同一锁
- `Lock()`不可重入 → 死锁（同线程第二次acquire永远阻塞）
- `RLock()`可重入 → 安全

### 6h巡检脚本 (luban_patrol.py V2)

按`task_id`分组追踪，解决多会话并发日志混淆问题：
- 每个task_id对应一次完整路由（route_in → sdk_call → sdk_ok/fail → result）
- 输出：健康状态、成功率、平均耗时、路由分布、失败/降级详情
- 告警：0条=OK，有告警=WARN

Cronjob: `03873be43894`，每6小时执行

### luban_monitor.py语法bug修复

3处f-string中`e.get(event,)`改为`e.get('event','')`：
- 第103行 `get_recent_events()` guard事件
- 第105行 `get_recent_events()` stop_hook事件  
- 第116行 `get_bypass_events()` guard_block

裸变量名`event`/`tool`/`file_path`/`reason`在f-string里不是字符串字面量，Python会查找局部变量→NameError。

### 用户偏好

主人明确说：真实运行比人造测试更能暴露问题。日志+定时巡检 > 压力测试。
不需要做压测，让系统在真实场景中运行，6小时巡检自动发现问题。