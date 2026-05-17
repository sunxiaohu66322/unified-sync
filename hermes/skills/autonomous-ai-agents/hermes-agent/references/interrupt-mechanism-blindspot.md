# Interrupt Mechanism — File Tools Blind Spot

## Problem (discovered 2026-05-15)

When a Hermes session appears stuck — not responding to user messages, steer, or Ctrl+C — the root cause may be that file tools (`patch`, `read_file`, `write_file`) do not check `is_interrupted()` during execution.

### Symptoms

1. **User messages ignored**: `/steer`, `/queue`, or typed messages have no effect while a file tool is executing
2. **Ctrl+C requires multiple presses**: First Ctrl+C sets `_interrupt_requested=True` but the running tool doesn't see it. Second Ctrl+C (within 2s) triggers force exit via `event.app.exit()`
3. **Steer messages lost**: `clear_interrupt()` drops `_pending_steer` (sets it to None), so any queued steer text is discarded when interrupt fires

### Root Cause

The interrupt mechanism in Hermes has two layers:

1. **Agent loop level**: `_interrupt_requested` flag checked between tool calls (sequential mode) and between API calls. This works correctly.
2. **Tool level**: `is_interrupted()` per-thread signal checked inside long-running tools. This is where the gap exists.

**Tools that DO check `is_interrupted()`** (in `tools/*.py`):
- `terminal_tool.py` — checks interrupt during command execution
- `browser_tool.py` — checks interrupt during browser operations
- `code_execution_tool.py` — checks interrupt during Python execution
- `web_tools.py` — checks interrupt during web search/extract
- `mcp_tool.py` — checks interrupt during MCP calls
- `vision_tools.py` — checks interrupt during image analysis
- `send_message_tool.py` — checks interrupt before sending
- `process_registry.py` — checks interrupt during process management

**Tools that DO NOT check `is_interrupted()`**:
- `file_tools.py` — `patch_tool()`, `read_file_tool()`, `write_file_tool()`, `search_tool()` all run to completion without any interrupt check

### Why This Matters

File tools can take significant time:
- `patch_tool()` with V4A multi-file patches — file locking, staleness checks, diff computation
- `read_file_tool()` on large files — reads up to 500 lines, with offset/limit
- `write_file_tool()` on large content — writes + verification

When Phoenix (or any plugin) triggers a patch operation that takes 50+ seconds, the entire agent is blocked. Interrupt signals, steer messages, and even Ctrl+C cannot stop the tool mid-execution.

### Interrupt Architecture (for reference)

```
tools/interrupt.py:
  _interrupted_threads: set[int]  — per-thread interrupt tracking
  set_interrupt(active, thread_id) — add/remove thread from set
  is_interrupted() — check if current thread is in set

AIAgent.interrupt():
  1. Sets self._interrupt_requested = True
  2. Calls _set_interrupt(True, self._execution_thread_id)
  3. Fans out to worker threads (_tool_worker_threads)
  4. Propagates to child agents (_active_children)

AIAgent.clear_interrupt():
  1. Sets self._interrupt_requested = False
  2. Calls _set_interrupt(False, self._execution_thread_id)
  3. Clears worker thread signals
  4. DROPS self._pending_steer = None  ← steer messages lost!

CLI Ctrl+C handler (cli.py ~line 10745):
  First press → agent.interrupt() + print "⚡ Interrupting agent..."
  Second press (within 2s) → print "⚡ Force exiting..." + event.app.exit()

Agent loop interrupt checks (run_agent.py):
  - Between tool calls (sequential mode, line ~10159)
  - Before API calls (streaming, line ~6784)
  - During API streaming (periodic joins with interrupt check)
  - Before Codex streams (line ~6114)
```

### Proposed Fix

Add `is_interrupted()` checks at key points in `file_tools.py`:

1. **`patch_tool()`**: Check before file locking acquisition and before the actual patch operation
2. **`read_file_tool()`**: Check before reading the file content
3. **`write_file_tool()`**: Check before writing content
4. **`search_tool()`**: Check before starting the search

Pattern (from other tools):
```python
from tools.interrupt import is_interrupted
if is_interrupted():
    return json.dumps({"error": "[interrupted]", "interrupted": True}, ensure_ascii=False)
```

### Diagnosis Commands

```bash
# Check which tools check is_interrupted
grep -rn "is_interrupted" ~/.hermes/hermes-agent/tools/*.py

# Verify file_tools.py does NOT check it
grep -n "is_interrupted" ~/.hermes/hermes-agent/tools/file_tools.py
# Expected: no output

# Check interrupt mechanism implementation
cat ~/.hermes/hermes-agent/tools/interrupt.py

# Check agent interrupt/steer/clear_interrupt methods
sed -n '4583,4740p' ~/.hermes/hermes-agent/run_agent.py

# Check CLI Ctrl+C handler
sed -n '10745,10830p' ~/.hermes/hermes-agent/cli.py
```

### Related Issues

- **Steer message loss**: `clear_interrupt()` drops `_pending_steer`. If user sends steer then Ctrl+C, the steer text is gone. This is by design (hard interrupt supersedes steer), but means corrections via steer+interrupt are always lost.
- **Double Ctrl+C force exit**: `event.app.exit()` exits prompt_toolkit's event loop but doesn't guarantee the Python thread running the tool terminates. The tool may continue running in the background until it completes naturally.