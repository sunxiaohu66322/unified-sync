# execute_code Token Truncation — Full Cause-and-Effect Analysis

**Date**: 2026-05-06
**Status**: ✅ DeepSeek 对抗审查通过（2轮，无🔴高漏洞），gateway 已重启

---

## 1. Symptom

Hermes agent crashes with `execute_code` tool call truncation errors:

```
finish_reason='length' → completion repair retries 2 times → all fail →
"Response truncated — incomplete tool calls skipped"
```

Every Hermes window (both new and existing) encounters this when the model generates a long `execute_code` call.

---

## 2. Root Cause Chain

### Primary Root Cause: `max_tokens` never reaches the API request

```
config.yaml (max_tokens: 131072)
    ↓
gateway/run.py::_resolve_runtime_agent_kwargs()
    ↓ DOES NOT include max_tokens in returned dict
    ↓
AIAgent.__init__(max_tokens=None)  ← default value
    ↓
self.max_tokens = None
    ↓
_build_api_kwargs() → transport → build_kwargs()
    ↓ max_tokens=None → omitted from API request
    ↓
xfyun/astron-code-latest API uses default max_tokens=2048
    ↓
Any response > 2048 tokens → finish_reason='length'
    ↓
Continuation mechanism: _boost_base = 4096 (fallback for None)
    ↓
_boost = 4096 * 2 = 8192, capped at 131072 → 8192
    ↓
Continuation also truncated at 2048 (API default)
    ↓
Completion repair: 2 retries, each also limited to 2048
    ↓
All retries fail → "Response truncated — incomplete tool calls skipped"
```

### Why the Gateway Doesn't Pass `max_tokens`

In `gateway/run.py`, `_resolve_runtime_agent_kwargs()` resolves `api_key`, `base_url`, `provider`, `api_mode`, etc. from the route config, but **never reads `max_tokens` from config.yaml**. The `AIAgent` is created with `**turn_route["runtime"]`, which lacks `max_tokens`.

### Why `execute_code` Is Especially Affected

The `execute_code` tool requires the model to write Python code as a parameter value. This naturally produces long outputs (often 2000+ tokens for the code alone). With `max_tokens=2048` (the xfyun default), even a moderately complex script exceeds the limit.

---

## 3. Contributing Factors

| Factor | Impact | Status |
|--------|--------|--------|
| `max_tokens` not passed from config to AIAgent | **Critical** — root cause | Fixed |
| `MODEL_CONTEXT_LIMIT` hardcoded at 200K | Medium — premature force_close for 1M-context models | Fixed (previous session) |
| `ephemeral_max_output_tokens` cap at 32768 | Medium — limited continuation budget | Fixed (previous session) |
| No per-model `max_output_tokens` mapping | Low — would help with models that silently truncate | Not yet implemented |
| `execute_code` tool encourages long outputs | Low — architectural, not fixable without redesign | Mitigated via phoenix_execute MCP bridge |

---

## 4. Fix Implementation

### Fix 1: `run_agent.py` — Resolve `max_tokens` from config.yaml

**Before**: `self.max_tokens = max_tokens  # None = use model default`

**After**: Store `max_tokens` as `_pending_max_tokens`, then resolve after `_agent_cfg` is loaded:

```python
# In __init__:
self._pending_max_tokens = max_tokens

# After _agent_cfg is loaded:
if self._pending_max_tokens is not None:
    self.max_tokens = self._pending_max_tokens
else:
    _model_cfg = _agent_cfg.get("model", {})
    _cfg_max_tokens = _model_cfg.get("max_tokens")
    if _cfg_max_tokens is not None:
        self.max_tokens = int(_cfg_max_tokens)  # 131072 from config.yaml
    else:
        self.max_tokens = None
```

### Fix 2: `chat_completions.py` — Safety net for `max_tokens=None`

When `max_tokens` is still `None` after all resolution, default to `131072` instead of omitting the parameter:

```python
if max_tokens is None and ephemeral is None:
    max_tokens = 131072
```

This ensures that even if config.yaml read fails, the API request includes `max_tokens=131072` instead of letting the provider use its own (potentially very low) default.

---

## 5. Verification Plan

1. Start a new Hermes window with astron-code-latest
2. Give it a task that requires `execute_code` with a long script
3. Verify that `max_tokens=131072` is included in the API request
4. Verify that `finish_reason='length'` no longer occurs for normal-length responses
5. Verify that the continuation mechanism works correctly if a response does exceed 131072 tokens

---

## 6. Remaining Considerations

### Per-Model Output Token Limits

Some models have actual output token limits lower than 131072:
- **DeepSeek V4 Pro**: ~8K single-turn output limit (API accepts 131072 but silently truncates)
- **astron-code-latest**: Unknown exact limit, but 131072 seems to work
- **GLM-5**: Unknown

If a model silently truncates at its real limit despite accepting `max_tokens=131072`, the continuation mechanism should handle it. But adding per-model `max_output_tokens` to `model_metadata.py` would allow smarter capping.

### `execute_code` Architecture

The `execute_code` tool fundamentally requires long outputs. The `phoenix_execute` MCP bridge (added in previous session) provides an alternative that uses shorter command strings. But the internal `execute_code` tool will still be used by the Hermes agent directly.
