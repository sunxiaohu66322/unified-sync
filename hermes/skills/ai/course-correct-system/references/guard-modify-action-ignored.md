# Guard action="modify" 被Gateway忽略导致双重执行 (V11修复)

**日期**: 2026-05-15
**严重程度**: 🔴 高 — 鲁班完全形同虚设

## 现象

Guard检测到代码文件操作，pool_execute成功执行了鲁班任务，但原始write_file/patch也正常执行了。最终文件内容是write_file的版本，鲁班的结果被覆盖。

## 根因

Guard的pre_tool_call在pool/delegate成功时返回`action="modify"`，意图是"我已经修改了，不需要原始工具调用"。

但Gateway的`get_pre_tool_call_block_message()`（hermes_cli/plugins.py 第1236行）只处理`action="block"`：

```python
for callback in callbacks:
    result = callback(...)
    if result.get("action") != "block":
        continue  # ← modify被跳过！
    block_message = result.get("message", "")
```

`action="modify"` → `continue` → 返回None → 工具正常执行。

## 完整调用链

```
Guard pre_tool_call
  → _is_code_file_operation() 检测到.py文件
  → _determine_guard_level() → HARD
  → _luban_guard_log(event="block")  ← 注意：这只是"检测到"，不是"已拦截"
  → pool_execute() 成功
  → return {"action": "modify", "message": "✅ 鲁班SDK连接池已执行..."}
       ↓
Gateway get_pre_tool_call_block_message()
  → if action != "block": continue  ← modify被忽略
  → return None
       ↓
write_file正常执行 → bytes_written: 16890 → 鲁班结果被覆盖
```

## 证据链（session f49219排查）

1. 守卫日志：2条event="block"记录（douyin_analyze.py + douyin_mcp_server.py），session_id为空
2. agent.log：Pool初始化成功 1/1 clients ready（21:42:06）
3. agent.log：Pool初始化后无pool_execute日志（成功时不记录，只有异常才有logger.error）
4. luban-system.jsonl：无13:42 UTC之后的记录（pool不走luban_daemon，直接用claude_code_sdk）
5. Session消息：write_file直接返回bytes_written，无"鲁班强制路由"block消息
6. 文件大小：douyin_analyze.py = 16890 bytes = write_file版本（鲁班版本被覆盖）

## 修复

`plugins/course-correct/__init__.py` 两处修改：

**第一处（行629，pool成功）**：
```python
# 旧
return {"action": "modify", "message": "✅ 鲁班SDK连接池已执行..."}

# 新
return {
    "action": "block",
    "message": (
        f"✅ 鲁班SDK连接池已执行（路径: pool, 耗时: {duration_ms}ms）\n"
        f"📝 任务: {task_hint}\n"
        f"📄 结果: {result_text}\n"
        f"💡 连接池常驻待命，无需冷启动\n"
        f"⚠️ 原始write_file/patch操作已被拦截，鲁班已代替执行。无需再次操作此文件。"
    ),
}
```

**第二处（行658，delegate成功）**：同上，action改为block，添加⚠️提示。

## 为什么不用modify？

Gateway的plugin hook系统设计上只支持两种action：
- `block`：阻止工具执行，返回error消息给模型
- `modify`：理论上替换工具参数，但**Gateway没有实现modify的处理逻辑**

在modify被实现之前，pool/delegate成功时必须返回block，否则双重执行。

## 排查方法论

1. 守卫日志有event="block"但session中无block消息 → Guard返回值被忽略
2. agent.log中Pool初始化成功但无pool_execute日志 → 成功时不记录（只有异常记录）
3. luban-system.jsonl无记录 → pool不走daemon，直接用SDK
4. 文件大小=write_file的bytes_written → 确认write_file覆盖了鲁班结果
5. Gateway代码grep `action.*block` → 发现只认block不认modify

## 教训

1. **Guard日志的event="block"只是"检测到需要拦截"，不是"已拦截成功"**。要确认拦截是否生效，必须看session中是否有block消息。
2. **plugin hook返回值必须和Gateway处理逻辑对齐**。返回Gateway不认识的action等于没返回。
3. **双重执行比不执行更危险**——鲁班执行了+write_file也执行了，看起来"正常"但鲁班结果被覆盖，等于鲁班白做。

## Bug 2 同批修复：pool_execute无超时导致session卡死（V11修复）

**与Bug 1同日发现并修复**。`_luban_pool_execute`有三条执行路径，其中两条无超时保护：

| 路径 | 条件 | 超时 | 风险 |
|------|------|------|------|
| ThreadPoolExecutor | `loop.is_running()=True` | 180s ✅ | 安全 |
| `loop.run_until_complete()` | `loop.is_running()=False` | 无 ❌ | 卡死 |
| `asyncio.run()` | worker thread RuntimeError | 无 ❌ | 卡死 |

Gateway的`_invoke_tool`在工作线程中执行，`asyncio.get_event_loop()`在worker thread中抛RuntimeError→走路径3→SDK卡住时Gateway工作线程无限等待→session冻结。

**V11修复**：统一所有路径走`ThreadPoolExecutor + future.result(timeout=180)`，添加`concurrent.futures.TimeoutError`异常处理返回`pool_timeout`。

**实际影响**：session f49219在23:11:23被Guard拦截`patch doubao_client.py`，pool_execute走无超时路径卡死19分30秒，session被强制中断（interrupted=True）。session 463d0f卡死7小时36分钟。

**关键教训**：asyncio在worker thread中的行为与主线程不同——`asyncio.get_event_loop()`可能抛RuntimeError，导致走`asyncio.run()`路径。所有plugin hook中的async代码必须统一走ThreadPoolExecutor+timeout，不能依赖asyncio原生路径。
