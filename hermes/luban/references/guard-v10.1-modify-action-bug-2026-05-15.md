# Guard V10.1 → V11 — "modify" Action Bug + SDK Timeout 卡死

**日期**: 2026-05-15
**Session**: 463d0f (7小时36分冻结) + f49219 (modify→block根因确认)
**严重度**: P0 — 导致session完全卡死

## 现象

Session 463d0f在00:00:03冻结，直到07:32:48才被标记interrupted。期间Gateway进程存活（07:00还有Telegram超时错误），但内部逻辑冻结。

Session f49219排查确认：Guard的pool_execute成功执行了鲁班任务，但write_file也正常执行了，鲁班结果被覆盖（douyin_analyze.py=16890字节=write_file版本）。

## 4个Bug

### Bug 1: Guard返回"modify"但Gateway只认"block" — ✅ V11已修复

**位置**: `hermes_cli/plugins.py:1205` (Gateway) + `plugins/course-correct/__init__.py:629,658` (Guard)

```python
# Gateway的pre_tool_call处理逻辑
if result.get("action") != "block":
    continue  # ← "modify"被跳过，等于没拦截
```

**Guard代码**返回`{"action": "modify"}`，意图是"拦截+让LubanPool替代执行"。但Gateway只处理`action=="block"`，其他action值全部跳过。

**后果**：
- Guard拦截了write_file/patch → 创建LubanPool → LubanPool执行成功
- 但Gateway忽略了modify响应 → write_file/patch照常执行
- LubanPool的结果被丢弃，write_file覆盖了鲁班版本

**V11修复**（2026-05-15落地）：
- `__init__.py` 行629（pool成功）：`action="modify"` → `action="block"`，message添加"⚠️原始操作已被拦截"
- `__init__.py` 行658（delegate成功）：同上
- Gateway现在正确拦截原始工具调用，鲁班结果不被覆盖

**证据**（session f49219排查）：
1. 守卫日志：2条event="block"记录，session_id为空
2. agent.log：Pool初始化成功 1/1 clients ready（21:42:06）
3. Session消息：write_file直接返回bytes_written，无"鲁班强制路由"block消息
4. 文件大小：douyin_analyze.py = 16890 bytes = write_file版本（鲁班版本被覆盖）

### Bug 2: LubanPool SDK receive_response()无超时 → pool_execute无超时卡死 — ✅ V11已修复

**位置**: `plugins/course-correct/__init__.py` 行63-93 (`_luban_pool_execute`)

**机制**：pre_tool_call hook是同步阻塞的——hook不返回，tool不执行，Gateway主循环卡住。

**根因**：`_luban_pool_execute`有三条执行路径：
1. `loop.is_running()=True` → `ThreadPoolExecutor + future.result(timeout=180)` ✅ 有超时
2. `loop.is_running()=False` → `loop.run_until_complete()` ❌ 无超时
3. `RuntimeError`（worker thread中`asyncio.get_event_loop()`抛异常）→ `asyncio.run()` ❌ 无超时

Gateway的`_invoke_tool`在工作线程中执行，`asyncio.get_event_loop()`在worker thread中抛RuntimeError，走路径3→`asyncio.run()`无超时→SDK卡住时Gateway工作线程无限等待。

**时间线**（session 463d0f 7小时冻结 + session f49219 19分30秒冻结）：
- 23:58:39 — 第1次拦截，LubanPool创建，SDK调用成功（modify被忽略）
- 23:59:26 — 第2次拦截，LubanPool创建，SDK调用成功（modify被忽略）
- 00:00:03 — 第3次拦截，LubanPool创建，SDK调用卡死 → hook永不返回 → session冻结

**V11修复**（2026-05-15落地）：
- 统一所有路径走`ThreadPoolExecutor + future.result(timeout=180)`
- 添加`concurrent.futures.TimeoutError`异常处理，返回`pool_timeout`
- 消除了`loop.run_until_complete()`和`asyncio.run()`两条无超时路径

### Bug 3: `sys` vs `_sys` 变量名 — ⚠️ 待修复

**位置**: `plugins/course-correct/__init__.py:142`

```python
# Line 35
import sys as _sys

# Line 142 (错误)
sys.executable   # ← NameError: name 'sys' is not defined
# 应该用
_sys.executable
```

### Bug 4: 版本号未更新 — ⚠️ 待修复

`_LUBAN_GUARD_VERSION` 仍为 "v8.0"，应为 "v11"。

## 根因链路

**Bug 1 — 双重执行（modify被Gateway忽略）**：
```
Hermes patch/write_file .py文件
  → Guard拦截（hard级别）
    → 创建LubanPool，调SDK
      → SDK返回结果
        → Guard返回 {"action": "modify"}
          → Gateway: action != "block" → 跳过
            → write_file/patch照常执行 ← Bug 1
              → LubanPool结果被覆盖
```

**Bug 2 — 无超时卡死（pool_execute在worker thread无保护）**：
```
Gateway _invoke_tool在工作线程执行
  → asyncio.get_event_loop() → RuntimeError
    → asyncio.run(_luban_pool_execute_async) → 无超时
      → Claude Code SDK卡住
        → Gateway工作线程无限等待
          → session卡死19分钟(session f49219) / 7小时(session 463d0f)
            → interrupted=True
```

**Session f49219完整链路**：
```
21:42 Guard首次拦截write_file → modify被忽略 → write_file正常执行
23:07 死胡同熔断（连续5次修补操作）
23:11 Guard拦截patch doubao_client.py → pool_execute走无超时路径 → SDK卡住
23:11+19m30s session被强制中断 → 修复工作未完成
```

## 修复清单

| # | Bug | 修复 | 状态 |
|---|-----|------|------|
| 1 | Guard返回"modify" | 改返回`{"action": "block"}`，两处（行629+658） | ✅ V11已修复 |
| 2 | pool_execute无超时 | 统一ThreadPoolExecutor + future.result(timeout=180) + TimeoutError处理 | ✅ V11已修复 |
| 3 | sys→_sys | line 142变量名修正 | ⚠️ 待修复 |
| 4 | 版本号 | v8.0 → v11 | ⚠️ 待修复 |

## 关键教训

1. **Gateway hook机制只认"block"** — 任何其他action值都被静默忽略。Guard不能假设Gateway会处理"modify"语义。
2. **pre_tool_call hook是同步阻塞的** — 如果hook内部有网络调用（SDK/HTTP），必须加超时。否则一次卡死=整个session冻结。
3. **import别名必须一致** — `import sys as _sys`后用`sys`是低级错误，但很难发现（因为只在降级路径触发）。
4. **LubanPool每次拦截都重建** — 3次拦截=3个LubanPool实例，说明pool没有被复用。这也是资源浪费。
5. **双重执行比不执行更危险** — 鲁班执行了+write_file也执行了，看起来"正常"但鲁班结果被覆盖，等于鲁班白做。Guard日志event="block"只是"检测到需要拦截"，不是"已拦截成功"。
6. **asyncio在worker thread中的陷阱** — `asyncio.get_event_loop()`在非主线程中可能抛RuntimeError，导致走`asyncio.run()`路径。如果该路径没有超时保护，SDK卡住=整个线程卡死。所有plugin hook中的async代码必须统一走ThreadPoolExecutor+timeout。
7. **Gateway不传session_id给Guard** — `run_agent.py`三处调用`get_pre_tool_call_block_message`时只传了`task_id`，未传`session_id`，导致Guard日志session_id为空，影响调试追溯。

## Session f49219 完整根因链路

Session f49219在23:11:23被Guard拦截`patch doubao_client.py`，触发pool_execute走无超时路径（worker thread中asyncio.run()），SDK卡住导致Gateway工作线程无限等待19分30秒，session被强制中断（interrupted=True）。

**关键时间线**：
- 21:42:01 — Pool初始化触发（Guard首次拦截write_file douyin_analyze.py）
- 21:42:06 — Pool初始化完成（1/1 clients ready）
- 21:42:39 — 插件重新发现（course-correct注册pre_tool_call hook）
- 23:07:36 — 死胡同熔断（连续5次修补操作）
- 23:11:23 — Guard拦截patch doubao_client.py（最后一条phoenix日志）
- 23:11:23+19m30s — session被强制中断（interrupted=True）
- 23:30:53 — session文件被标记为终止

**该session未使用鲁班**：58条消息中无任何delegate_task调用，所有代码工作均直接完成（write_file/patch），Guard拦截了但modify被Gateway忽略。
