# MCP Tool Debugging Reference

## Architecture: Why Process Boundaries Matter

Hermes MCP tools use a 3-process model:

```
CLI Session (PID Y)          Gateway (PID X)              Server (PID Z)
+------------------+        +------------------+        +------------------+
|  MCP Client     | stdio  |  MCP Server      | stdio  |  actual server   |
|  (mcp_tool.py) |<------>|  (lifecycle)     |<------>|  (server.py)     |
|  call_tool()   |        |  hooks           |        |  win-tools etc   |
+------------------+        +------------------+        +------------------+
```

**Critical:** Gateway hooks run in the Gateway process. MCP client runs in the CLI Session process. They do NOT share memory space. A `gateway:startup` hook cannot patch `mcp_tool.py` in the CLI session.

---

## ClosedResourceError Root Cause

**Symptom:** `MCP call failed: ClosedResourceError: ` — server becomes permanently unreachable after circuit breaker threshold (3 errors).

**Root cause chain:**
1. `server.py` process dies or pipe closes -> anyio raises `ClosedResourceError()` with empty message
2. `ClientSession._receive_loop()` catches it -> logs debug, exits silently, does NOT notify lifecycle manager
3. Next `call_tool()` raises `ClosedResourceError: ` to Hermes
4. `_is_session_expired_error()` checks `str(exc).lower() in _SESSION_EXPIRED_MARKERS` -> empty string -> `if not msg: return False`
5. Falls through to `_bump_server_error()` -> 3 times -> circuit breaker -> server disabled

**Key code locations:**
- `_SESSION_EXPIRED_MARKERS`: `~/.hermes/hermes-agent/tools/mcp_tool.py` L1664
- `_is_session_expired_error()`: `~/.hermes/hermes-agent/tools/mcp_tool.py` L1673-1696
- `if not msg: return False`: `~/.hermes/hermes-agent/tools/mcp_tool.py` L1694 (the bug)
- `_receive_loop` silent exit: MCP SDK source, not in hermes-agent repo

---

## Fix: Patch mcp_tool.py Directly

This is the correct fix location. Two changes needed:

**Change 1 - Extend `_SESSION_EXPIRED_MARKERS`** (L1664):
```python
_SESSION_EXPIRED_MARKERS: tuple = (
    "invalid or expired session",
    "expired session",
    "session expired",
    "session not found",
    "unknown session",
    # Transport-death exceptions (empty message but indicate dead transport)
    "closedresource",
    "closed resource",
    "endofstream",
    "end of stream",
    "broken pipe",
    "connection reset",
)
```

**Change 2 - Fix `if not msg:` guard** (L1694):
```python
# Original:
if not msg:
    return False

# Fixed:
if not msg:
    # ClosedResourceError/EndOfStream/BrokenPipeError have empty messages
    # but indicate dead transport - these should always trigger reconnect
    exc_name = type(exc).__name__
    if exc_name in ("ClosedResourceError", "EndOfStream", "BrokenPipeError",
                    "ConnectionResetError", "ConnectionRefusedError", "TimeoutError"):
        return True
    return False
```

---

## Why sitecustomize.py Failed

`sitecustomize.py` in `venv/lib/python3.12/site-packages/` was supposed to patch `builtins.__import__` before hermes loads, then lazily patch `mcp_tool` on first import. This failed because:

1. **sys.modules caching**: `sitecustomize` appeared in `sys.modules` but with empty dict (only `__builtins__`), meaning Python's zipimporter loaded a stale/cached version from a `.zip` archive, not the file on disk.
2. **venv site-packages not in early sys.path**: The venv's site-packages is at index 3+, after `''` (cwd) and standard library paths. Python finds sitecustomize via site module scanning, but zipimporter can still serve a cached version.
3. **Process isolation**: Even if sitecustomize ran correctly in the venv python, the CLI session that imports `mcp_tool` is a separate process from the gateway. The patch only affects the process where it runs.

---

## Gateway Hook Lifecycle (for reference)

Gateway hooks (`~/.hermes/hooks/<name>/HOOK.yaml`) are discovered by `HookRegistry.discover_and_load()` and registered for events. The `gateway:startup` event fires in `run.py` L2691:

```python
await self.hooks.emit("gateway:startup", {
    "gateway": self,
    "timestamp": datetime.utcnow().isoformat(),
})
```

This happens AFTER all adapters (including MCP servers) are connected. Hooks in the gateway process cannot affect the CLI session process.

---

## Diagnostic Commands

```bash
# Check if mcp_tool is patched (look for _closedresource_patched marker)
python3 -c "from tools import mcp_tool; print('_closedresource_patched:', getattr(mcp_tool._is_session_expired_error, '_closedresource_patched', False))"

# Check _SESSION_EXPIRED_MARKERS contents
python3 -c "from tools import mcp_tool; print(mcp_tool._SESSION_EXPIRED_MARKERS)"

# Verify ClosedResourceError detection
python3 -c "
from anyio import ClosedResourceError
from tools import mcp_tool
print('ClosedResourceError():', mcp_tool._is_session_expired_error(ClosedResourceError()))
"

# Check for zombie MCP server processes
ps aux | grep 'win-tools/server.py' | grep -v grep

# Check gateway log for MCP errors
grep -i 'closedresource\|mcp.*error\|circuit.*break' ~/.hermes/logs/gateway.log
```

---

## Circuit Breaker is Session-Local

**Key architectural fact:** Circuit breaker state (`_server_error_counts`, `_server_breaker_opened_at`) is **per-CLI-session**, not global. Each Hermes Agent session has independent circuit breaker state for the same server.

**Practical consequences:**
- If Session A trips the circuit breaker for `win-tools`, Session B still works fine
- Circuit breaker only affects the session where it tripped — does NOT disable the server itself
- Auto-retry after ~60s within the same session

**Implication:** If `ClosedResourceError:` appears, first check if the server is actually healthy before assuming it's down.

---

## Diagnostic Path: Server vs. Circuit Breaker

**Step 1: Test server directly (not through Hermes)**
```bash
# For stdio JSON-RPC servers like win-tools:
echo '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"1.0"}}}' | python3 /home/simon/.hermes/mcp-servers/win-tools/server.py
# Returns JSON immediately if healthy
```

**Step 2: Test backend connectivity**
```bash
# For WinRM servers:
python3 -c "
from pypsrp.client import Client
c = Client('192.168.0.107', username='Administrator', password='...', ssl=True, port=5986, auth='basic', cert_validation=False)
stdout, streams, had_errors = c.execute_ps('echo test')
print('WinRM OK:', stdout)
c.close()
"
```

**Step 3: Check process**
```bash
pgrep -af "mcp-servers/win-tools"
ls -la /proc/*/cwd 2>/dev/null | grep win-tools
```

**Decision tree:**
- Server responds to direct JSON-RPC → circuit breaker issue, will auto-reset
- Server process running but not responding → hung, needs restart
- Server process not running → died, needs restart
- WinRM works but MCP fails → MCP layer problem, check bridge

---

## Phoenix Memory Steward - Iteration Budget

Phoenix Memory Steward uses an iteration budget (default 90). When exhausted, it generates a summary and stops - **this is normal behavior, not a crash**. The system will resume on next invocation.

Phoenix tracks iterations via `PhoenixMemory._iteration_budget` or similar. To continue processing after budget exhaustion:
- Wait for scheduled cronjob to fire (realtime scan every 5min, cold-start at 4am, global digest at 5am)
- Or manually invoke `python3 memory_steward.py realtime` to continue
