---
name: mcp-closedresource-fix
version: 1.0
description: 修复Hermes MCP客户端无法识别ClosedResourceError导致stdio MCP server永久不可用的bug
trigger: 当win-tools或其他stdio MCP server报ClosedResourceError且不自动重连时
---

# MCP ClosedResourceError 自动重连修复

## 问题根因

Hermes MCP客户端的 `_is_session_expired_error()` 函数在 `mcp_tool.py` L1694 有一个 `if not msg: return False` 的守卫。当 stdio MCP server 进程死亡或管道关闭时：

1. MCP SDK 的 `ClientSession._receive_loop` 捕获 `ClosedResourceError` 后**静默退出**（只打 debug 日志）
2. 后续 `call_tool()` 抛出 `ClosedResourceError`
3. `str(ClosedResourceError())` 返回空字符串 `""`
4. `_is_session_expired_error()` 因空消息返回 False
5. 不触发 `_handle_session_expired_and_retry()` → 走 `_bump_server_error` → 累积3次 circuit breaker → server 永久禁用

## 修复方案（已应用）

直接 patch `~/.hermes/hermes-agent/tools/mcp_tool.py` 两处：

### 1. 扩展 `_SESSION_EXPIRED_MARKERS`（L1664）

在原有5个 marker 后加入传输层死亡标记：
```python
"closedresource", "closed resource", "endofstream",
"end of stream", "broken pipe", "connection reset",
"connection refused", "timed out",
```

### 2. 修改空消息处理（L1694）

将 `if not msg: return False` 改为检查异常类型名：
```python
if not msg:
    exc_name = type(exc).__name__
    if exc_name in (
        "ClosedResourceError", "EndOfStream",
        "BrokenPipeError", "ConnectionResetError",
        "ConnectionRefusedError", "TimeoutError",
    ):
        return True
    for cls in type(exc).__mro__:
        if cls.__name__ in (
            "ClosedResourceError", "EndOfStream",
            "BrokenPipeError", "ConnectionResetError",
        ):
            return True
    return False
```

### 3. 关键限制：stdio transport 的 reconnect 无法中断阻塞 I/O

`_handle_session_expired_and_retry` 会设置 `_reconnect_event` 并等待最多 15 秒让 session 变为 ready。但对于 stdio transport：
- `session.call_tool()` 阻塞在读取 subprocess 的 stdout pipe
- reconnect 事件只在 `_wait_for_lifecycle_event()` 被调用时才能处理
- 但 `_wait_for_lifecycle_event()` 要等 `call_tool()` 完成才能运行
- 结果：stdio 模式下 reconnect 信号无法中断正在进行的 I/O

**实际表现**：ClosedResourceError（subprocess 管道关闭）会被识别并触发 reconnect，但 TimeoutError（subprocess 活着但卡住）会导致 reconnect 等待超时，最终走 circuit breaker。

**临时解决方案**：kill 掉卡住的 win-tools subprocess 进程，让 MCP 客户端重新 spawn：
```bash
kill $(pgrep -f 'mcp-servers/win-tools/server.py' | head -1)
```
新进程会在下一次 MCP 调用时自动启动。

## 验证

```bash
/home/simon/.hermes/hermes-agent/venv/bin/python3 -c "
import sys; sys.path.insert(0, '/home/simon/.hermes/hermes-agent')
from tools.mcp_tool import _is_session_expired_error
class ClosedResourceError(Exception): pass
print('ClosedResourceError():', _is_session_expired_error(ClosedResourceError()))
print('InterruptedError():', _is_session_expired_error(InterruptedError()))
print('Exception(\"random\"):', _is_session_expired_error(Exception('random')))
"
```

预期输出：True / False / False

## 当前状态（2026-05-07）

| 组件 | 状态 |
|------|------|
| Patch `_is_session_expired_error` | ✅ 已应用，空消息识别 TimeoutError/ClosedResourceError |
| Patch `_handle_session_expired_and_retry` | ✅ 已应用，reconnect 时取消 `_task` |
| Gateway MCP server | ✅ 正常，`hermes mcp test win-tools` 通过 |
| CLI 会话 MCP | ⚠️ CLI 会话的连接可能因历史 TimeoutError 而被 circuit breaker 阻断 |

### CLI 会话 MCP 恢复步骤

如果 CLI 会话 MCP 工具调用仍报 `TimeoutError`：
1. 等待 circuit breaker 冷却（60秒自动恢复）
2. 或手动测试：`hermes mcp test win-tools` — 通过即表示 gateway 端正常
3. 如果持续失败，需开启**新 CLI 会话**（当前会话的 MCP 客户端进程已积累错误计数）

### stdio transport 的根本限制

即使有 reconnect 逻辑，stdio 模式下 `session.call_tool()` 会阻塞在子进程的 stdout pipe I/O 上。
`CancelledError` 在 Python 3.11+ 是 `Exception` 的子类，理论上可被 `except Exception` 捕获，
但如果子进程 I/O 确实卡死，最可靠的恢复方式是：**开启新 CLI 会话**让 MCP 客户端重新 spawn 干净的子进程。

### 已清理的废弃方案

- `~/.hermes/hooks/mcp-closedresource-fix/` — gateway hook（已删除）
- `venv/lib/python3.12/site-packages/sitecustomize.py` — import hook（已删除）
  - 失败原因：sitecustomize 在 venv 中被加载但 `if _WANT_PATCH:` 块未执行，原因未明
