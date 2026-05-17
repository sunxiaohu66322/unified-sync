# delegate_task Subagent Model Override Bug (2026-05-09)

## Status: FIXED ✅ (2026-05-09)

## Problem

`delegate_task` subagents fail with `API call failed after 3 retries`. Logs show `provider=custom model=MiniMax-M2.7-highspeed`.

## Root Cause (Confirmed)

`_resolve_delegation_credentials()` in `delegate_tool.py:2236` — when `delegation.base_url` is present in config.yaml, the function takes the base_url branch and **hardcodes `provider="custom"`**, completely ignoring the `delegation.provider` setting.

### Code Path (delegate_tool.py:2260)

```python
if configured_base_url:          # ← base_url exists, takes this branch
    provider = "custom"          # ← HARDCODED! Ignores delegation.provider
    if "/anthropic" in base_lower:
        api_mode = "anthropic_messages"  # ← Correct but provider is wrong
```

When `base_url` is `https://api.minimaxi.com/anthropic`, the function:
1. Sets `provider = "custom"` (line 2283-2285, specific hostname check)
2. Sets `api_mode = "anthropic_messages"`
3. Returns `provider: custom` regardless of what `delegation.provider` says

The `custom` provider + MiniMax Anthropic-compatible API combination causes request format errors.

## Fix (2026-05-09 Verified)

**Remove `base_url` and `api_key` from delegation config**. Let the code take the provider branch instead, which uses `resolve_runtime_provider()` to correctly resolve the full credential bundle from the minimax provider definition.

### config.yaml — Correct

```yaml
delegation:
  model: MiniMax-M2.7-highspeed
  provider: minimax
  inherit_mcp_toolsets: true
  max_iterations: 300
  child_timeout_seconds: 600
```

### config.yaml — Wrong (triggers the bug)

```yaml
delegation:
  model: MiniMax-M2.7-highspeed
  provider: minimax              # ← IGNORED because base_url exists
  base_url: https://api.minimaxi.com/anthropic  # ← This triggers provider="custom" hardcoding
  api_key: ${AUXILIARY_APPROVAL_API_KEY}         # ← Redundant, provider branch resolves automatically
```

## Verification

1. **Single agent**: `delegate_task(goal="回复子agent测试成功")` → 3.99s, model=MiniMax-M2.7-highspeed ✅
2. **Parallel dual luban**: 2 subagents calling `luban_write_code` simultaneously → 42s total ✅
   - `/tmp/luban_parallel/task_a/task_a.py` — `def task_a(): return '鲁班分身A完成'` ✅
   - `/tmp/luban_parallel/task_b/task_b.py` — `def task_b(): return '鲁班分身B完成'` ✅

## Phoenix Route Exemption (Also Applied)

phoenix_full's `_on_session_start` and `_on_pre_api_request` already have `_delegate_depth > 0` checks to skip routing for subagents. This was applied in a previous session and remains active.

## Historical Investigation Layers

### Layer 1: Phoenix Override (Fixed in earlier session)
Phoenix's `on_session_start` hook was overriding subagent models via "evolution recommendation" routing. Fixed by adding `_delegate_depth > 0` check.

### Layer 2: Model Name Inheritance (Not the actual cause)
Investigated whether `effective_model = model or parent_agent.model` could inherit `xfyun/astron-code-latest` from parent. This was NOT the actual issue — when delegation.model is correctly resolved, `model` param is set and `parent_agent.model` fallback is never used.

### Layer 3: base_url Hardcoding (ACTUAL ROOT CAUSE — Fixed this session)
The `_resolve_delegation_credentials()` function hardcodes `provider="custom"` when `base_url` is present, ignoring `delegation.provider`. This was the actual root cause all along — even with Phoenix exemption, the provider was wrong.

## Key Internals

### _resolve_delegation_credentials() Branch Logic

1. **base_url branch** (line 2260): If `delegation.base_url` is set → `provider="custom"`, derive `api_mode` from URL pattern
2. **provider branch** (line 2295): If only `delegation.provider` is set → `resolve_runtime_provider()` returns full credential bundle (base_url, api_key, api_mode all resolved correctly)
3. **inherit branch**: If neither → inherit everything from parent agent

**Lesson**: When configuring delegation, prefer the provider branch (just `model` + `provider`) over the base_url branch. The provider branch is more robust because it leverages the existing provider infrastructure.

### AIAgent Model Normalization

In `run_agent.py` line 1083:
```python
if self.provider not in _AGGREGATOR_PROVIDERS:
    self.model = normalize_model_for_provider(self.model, self.provider)
```
- `_AGGREGATOR_PROVIDERS = frozenset({'kilocode', 'nous', 'ai-gateway', 'openrouter'})`
- For provider="custom", model name is NOT modified (MiniMax-M2.7-highspeed stays as-is)

## Related Files

- `~/.hermes/config.yaml` delegation section — only model + provider
- `~/.hermes/hermes-agent/tools/delegate_tool.py:2236` — `_resolve_delegation_credentials()`
- `~/.hermes/hermes-agent/plugins/phoenix_full/__init__.py` — subagent route exemption
- `~/.hermes/hermes-agent/run_agent.py` — AIAgent.__init__, pre_api_request hook
