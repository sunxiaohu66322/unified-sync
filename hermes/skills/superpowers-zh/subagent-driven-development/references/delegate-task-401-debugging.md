# delegate_task 401 Authentication Failure — Root Cause Atlas

When `delegate_task` subagents return "API call failed after 3 retries" with 401 errors,
the root cause is almost always one or more of these four bugs compounding.

## Symptom

Subagent HTTP request goes to wrong endpoint with wrong credentials:
- URL: `/chat/completions` instead of `/v1/messages`
- Authorization: `Bearer None` instead of `Bearer sk-cp-...`
- base_url: parent agent's endpoint (e.g. xfyun) instead of delegation config's MiniMax

## Root Cause 1: YAML `${VAR}` Not Expanded

**File**: `delegate_tool.py` → `_resolve_delegation_credentials()`

`config.yaml` delegation section uses `api_key: ${AUXILIARY_APPROVAL_API_KEY}`.
YAML parser preserves this as a literal string — it does NOT expand `${}` like shell.
The gateway process HAS the env var, but the code never calls `os.path.expandvars()`.

**Fix** (delegate_tool.py ~L2248):
```python
raw_key = str(cfg.get("api_key") or "").strip() or None
configured_api_key = os.path.expandvars(raw_key) if raw_key else None
```

**Diagnostic**: Run `os.path.expandvars("${AUXILIARY_APPROVAL_API_KEY}")` in the
gateway's Python context — should return 125-char key, not the literal `${...}`.

## Root Cause 2: api_mode Priority — `/anthropic` Check Too Late

**File**: `run_agent.py` → `AIAgent.__init__()` ~L1072

The api_mode resolution chain checks `if api_mode in {"chat_completions", ...}` FIRST.
Since subagents inherit `api_mode="chat_completions"` from the parent, the `/anthropic`
base_url check (which would set `api_mode="anthropic_messages"`) is never reached.

**Fix**: Move the `elif self._base_url_lower.rstrip("/").endswith("/anthropic")` check
BEFORE the `if api_mode in {...}` check in AIAgent.__init__.

## Root Cause 3: Duplicate api_mode Block Overwriting Correct Value

**File**: `run_agent.py` → `AIAgent.__init__()` ~L1101-1115 (REMOVED)

After Bug 2 fix was applied (inserting `/anthropic` check first), the ORIGINAL api_mode
block was left in place below it. The original block's `else` clause resets
`self.api_mode = "chat_completions"`, overwriting the correct `anthropic_messages`
set by the first block.

**Fix**: Delete the entire duplicate api_mode resolution block (15 lines). Only one
unified block should exist.

**Lesson**: When inserting a fix "before" existing logic, verify the old logic is
either removed or made unreachable. Leaving both creates a silent override.

## Root Cause 4: `api_key=None` Becomes String `"None"` in httpx

**File**: `run_agent.py` → `_create_request_openai_client()` + 3 `_credential_refresh()` methods

When `api_key` is Python `None`, passing it to httpx/OpenAI client causes
`str(None)` → `"None"` in the Authorization header: `Bearer None`.

**Fix** (4 locations):
```python
_client_kwargs["api_key"] = api_key if api_key is not None else ""
```

## Diagnostic Procedure

1. **Check request dump**: `~/.hermes/sessions/request_dump_*.json` — look at `url`
   and `headers.Authorization`
2. **Check gateway env**: `cat /proc/$(pgrep -f "gateway run")/environ | tr '\0' '\n' | grep AUXILIARY`
3. **Trace credential chain**: `_resolve_delegation_credentials()` → `_build_child_agent()`
   → `AIAgent.__init__()` → `_create_request_openai_client()`
4. **Add `[DIAG-AI]` prints**: In `AIAgent.__init__` end, print `model, provider,
   base_url, api_mode, api_key=SET/NOT_SET, delegate_depth`
5. **Gateway restart required**: Python caches imported modules. Code changes to
   `run_agent.py` or `delegate_tool.py` require `hermes gateway run --replace`.

## Key Insight: Gateway Process Module Caching

After editing `run_agent.py` or `delegate_tool.py`, the running gateway process
still uses the OLD in-memory module. You MUST restart the gateway for fixes to
take effect. Verify with: `ps -p $(pgrep -f "gateway run") -o lstart=` to check
when the process started vs when you edited the file.

## Auxiliary Client URL Rewriting

`auxiliary_client.py` has `_to_openai_base_url()` (L346-365) that strips `/anthropic`
from base URLs, converting `https://api.minimaxi.com/anthropic` → `https://api.minimaxi.com/v1`.
This is correct for OpenAI-compatible endpoints but breaks Anthropic Messages API.
The api_mode-based routing in `AIAgent` should bypass this, but if you see the
rewritten URL in logs, the api_mode is still wrong.

## resolve_runtime_provider() Signature Trap

`resolve_runtime_provider()` accepts NO arguments. Code that calls
`resolve_runtime_provider(requested=provider_name)` will raise TypeError.
This was found at `delegate_tool.py` L2293 but is in a dead code path
(the `configured_base_url` branch bypasses it).
