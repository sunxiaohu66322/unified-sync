# Provider-Specific Output Token Limits

## Problem Class

LLM providers advertise `max_tokens` support in their API, but the actual output
capacity can be far lower than what the API parameter accepts. Sending a large
`max_tokens` value to a provider that internally caps output causes:

- **Timeouts** — the provider hangs trying to generate more than it can
- **HTTP 500 / SSL-EOF** — connection drops mid-generation
- **`finish_reason='length'` truncation** — output cut off, tool-call arguments
  become invalid JSON, completion repair retries hit the same cap and also fail

This is NOT a config issue — it's a provider capability issue. The fix must cap
requests at the provider's real-world output limit, not just what the API accepts.

## Known Provider Output Caps

| Provider | API `max_tokens` | Real Output Cap | Symptoms When Exceeded |
|----------|-----------------|-----------------|----------------------|
| xfyun/astron-code-latest | Accepts 131072+ | ~800-1000 tokens | Timeout, HTTP 500, SSL-EOF, finish_reason='length' |
| DeepSeek | Accepts 131072+ | 8K+ (verified) | No issues at 8K |
| OpenRouter | Varies by model | Model-dependent | Standard truncation |

**Testing methodology**: Send progressively longer code-generation requests with
increasing `max_tokens`. Short code (~35 lines, ~231 tokens) succeeds in 9s.
Medium code (~98 lines, ~804 tokens) succeeds in 26s. Long code (>150 lines)
times out or returns HTTP 500.

## Fixes Applied (2026-05-06)

### 1. `agent/transports/chat_completions.py` — Provider-specific max_tokens cap

**Location**: Lines ~275-301 (in the `send()` method where `api_kwargs` are built)

**Pattern**: Before sending `max_tokens` to the API, check the provider and cap it.

```python
# Safety net: if max_tokens is None and no ephemeral override, default to 131072
# to prevent silent truncation from API defaults (e.g. xfyun defaults to 2048).
if max_tokens is None and ephemeral is None:
    max_tokens = 131072

# Provider-specific max_tokens cap: xfyun can't handle >8K output.
# Even when config says 131072, cap xfyun requests to 8192.
if provider_name == "xfyun" and max_tokens is not None:
    _xfyun_cap = min(max_tokens, 8192)
    if ephemeral is not None:
        _xfyun_cap = min(_xfyun_cap, ephemeral)
    api_kwargs.update(max_tokens_fn(_xfyun_cap))
```

**Pitfall**: The safety-net default of 131072 must NOT bypass the xfyun cap.
Order matters: set the safety-net default first, THEN apply the provider cap.
If reversed, the 131072 default would be set AFTER the xfyun cap, overwriting it.

### 2. `run_agent.py` — Continuation boost with provider-specific caps

**Location**: Line ~12831 (in the `restart_with_length_continuation` block)

**Pattern**: When the continuation loop boosts `ephemeral_max_output_tokens`,
cap the boost based on provider capability.

```python
if restart_with_length_continuation:
    _boost_base = self.max_tokens if self.max_tokens else 4096
    _boost = _boost_base * (length_continue_retries + 1)
    if getattr(self, 'provider', None) == 'xfyun':
        self._ephemeral_max_output_tokens = min(_boost, 8192)
    else:
        self._ephemeral_max_output_tokens = min(_boost, 32768)
```

**Why 8192 for xfyun**: The real output cap is ~800-1000 tokens, but 8192 gives
headroom for streaming chunking. Going above 8192 causes timeouts.
**Why 32768 for others**: Was previously 131072, which is excessive — most models
don't need that much in a continuation, and it wastes token budget.

### 3. `tools/code_execution_tool.py` — Tool description warning

**Location**: Line ~1566 (in the `execute_code` tool schema description)

**Pattern**: Add guidance in the tool description so the model self-limits output.

```
⚠️ IMPORTANT — Keep scripts under 150 lines. The xfyun/astron-code-latest
provider has a ~800-token output cap; longer scripts get truncated and fail.
For longer tasks, break into multiple execute_code calls or use terminal() directly.
```

**Why this works**: The model reads tool descriptions before generating tool calls.
A warning in the description is more effective than post-hoc truncation repair,
because it prevents the problem rather than trying to fix it after the fact.

### 4. `run_agent.py` — Dynamic MODEL_CONTEXT_LIMIT

**Location**: Line ~10495

**Before**: `MODEL_CONTEXT_LIMIT = 200_000` (hardcoded for GLM-5.1)
**After**: `_model_ctx = getattr(self, '_config_context_length', None) or 1_048_576`

**Why**: DeepSeek has 1M context. Hardcoding 200K caused premature `force_close`
when the context-safety guardrail calculated remaining tokens incorrectly.

## How to Add a New Provider Cap

When a new provider exhibits similar truncation behavior:

1. **Test the provider**: Send progressively longer outputs with increasing
   `max_tokens` to find the real cap. Record the results.

2. **Add to `chat_completions.py`**: Add a provider-specific branch in the
   `max_tokens` capping section, following the xfyun pattern.

3. **Add to `run_agent.py` continuation boost**: Add the provider to the
   `if/elif` chain in the `restart_with_length_continuation` block.

4. **Update tool descriptions**: If the provider is used as the default model,
   add a warning in `code_execution_tool.py` schema description.

5. **Record in `~/.hermes/CLAUDE.md`**: Add a row to the local modifications
   table with date, file, change, and reason.

6. **Restart gateway**: `sudo hermes gateway restart`

## Verification

```bash
# Check xfyun cap in chat_completions.py
grep -n "xfyun" ~/.hermes/hermes-agent/agent/transports/chat_completions.py

# Check continuation boost caps in run_agent.py
grep -n "ephemeral_max_output_tokens.*8192\|xfyun.*8192" ~/.hermes/hermes-agent/run_agent.py

# Check tool description warning
grep -n "xfyun.*800-token\|Keep scripts under 150" ~/.hermes/hermes-agent/tools/code_execution_tool.py

# Check dynamic MODEL_CONTEXT_LIMIT
grep -n "MODEL_CONTEXT_LIMIT\|_config_context_length" ~/.hermes/hermes-agent/run_agent.py

# Syntax check all three files
cd ~/.hermes/hermes-agent && python3 -c "import py_compile; py_compile.compile('run_agent.py', doraise=True); py_compile.compile('agent/transports/chat_completions.py', doraise=True); py_compile.compile('tools/code_execution_tool.py', doraise=True); print('All OK')"

# Gateway health
curl -s http://localhost:8642/v1/health
```
