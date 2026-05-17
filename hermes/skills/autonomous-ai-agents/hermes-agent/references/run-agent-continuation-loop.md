# run_agent.py Continuation Loop — Internal Architecture

## Overview

The `run_conversation()` method in `run_agent.py` (~14k lines) contains a continuation
loop that handles truncated responses (finish_reason="length"). When a model hits its
max output token limit mid-response, the loop appends the partial response and sends
a continuation prompt so the model can resume from where it left off.

## Key Variables (initialized ~line 10489-10496)

| Variable | Initial | Purpose |
|----------|---------|---------|
| `force_close` | `False` | Guardrail flag — when True, loop should return partial result |
| `length_continue_retries` | `0` | Count of continuation attempts |
| `total_output_tokens` | `0` | Accumulated output token count across continuations |
| `recent_output_tails` | `[]` | Last N response tails for repetition detection |
| `truncated_response_prefix` | `""` | Accumulated partial text across continuations |
| `restart_with_length_continuation` | `False` | Flag to restart the outer API call loop with boosted tokens |

## Guardrails (added in local modifications, ~line 11359-11410)

Three guardrails can set `force_close = True`:

1. **Total output budget** (`MAX_TOTAL_OUTPUT_TOKENS = 500K`): prevents runaway generation
2. **Context safety** (`CONTEXT_SAFETY_MARGIN = 10K`): forces close when remaining context < margin
3. **Repetition detection** (3-gram Jaccard > 0.9 over last 3 tails): stops stuck-in-loop generation

## Adaptive Continuation Prompt (~line 11417)

After 10 retries OR when `force_close` is True, the continuation prompt switches from
"continue where you left off" to "WRAP UP now — summarize and conclude."

## force_close Fix (applied 2026-05-05)

### Problem (original)

When a guardrail triggered `force_close = True`, the code at line 11264-11266 executed
`break`, jumping out of the API retry loop entirely. This skipped the continuation
message construction and the `if force_close:` partial-result return at line 11434.
The model neither continued writing nor returned the accumulated partial text.

### Fix Applied

Three changes were made:

| Fix item | Status | Line |
|----------|--------|------|
| Remove `break` after `force_close` | ✅ Applied | ~11266 (replaced with comment) |
| Add force_close fallback before continuation branch | ✅ Applied | ~11351-11374 |
| Add `if force_close:` return partial result inside continuation branch | ✅ Applied | ~11458-11470 |
| Initialize `_prompt = 0` | ✅ Applied | ~11411 |

### DeepSeek Review Findings

The initial fix plan (just remove the break) was reviewed by DeepSeek as adversarial
red team. Two high-severity edge cases were identified:

1. **`_trunc_msg is None`**: When `force_close` triggers from a non-`length` guardrail
   (e.g. output budget exceeded on a `finish_reason="stop"` response), `_trunc_msg`
   may be None. The continuation branch requires `assistant_message is not None`,
   so the `if force_close: return` inside that branch is unreachable.

2. **`_trunc_has_tool_calls`**: When `force_close` triggers on a response containing
   tool_calls, the continuation branch's `not _trunc_has_tool_calls` guard blocks
   entry, again making the `if force_close: return` unreachable.

Both cases are now handled by the force_close fallback block inserted BEFORE the
continuation branch entry point (~line 11351-11374).

### Control Flow (current, after fix)

```
finish_reason == "length" or force_close == True
  │
  ├─ log force_close activation (no break — falls through)
  │
  ├─ normalize truncated response → _trunc_msg
  ├─ check thinking-budget exhaustion → may return early
  │
  ├─ ★ force_close fallback: if force_close and (_trunc_msg is None or _trunc_has_tool_calls)
  │     → return partial result with reason  ← catches edge cases
  │
  ├─ continuation branch (requires _trunc_msg not None and no tool_calls)
  │   ├─ build interim message, accumulate prefix
  │   ├─ check guardrails → may set force_close = True
  │   ├─ build continuation prompt (adaptive if force_close or retries >= 10)
  │   ├─ if force_close: return partial result with reason  ← second safety net
  │   ├─ append continue_msg, set restart_with_length_continuation = True, break
  │   └─ (else) return partial result when MAX_CONTINUATIONS exceeded
  │
  └─ tool_call truncation handling (separate branch)
```

### Pitfalls for Future Modifications

1. **Never re-add a `break` in the `if force_close:` block at the top of the
   `finish_reason == "length" or force_close` branch.** The break was the original
   bug — it makes the partial-result return unreachable.

2. **The force_close fallback must stay BEFORE the continuation branch entry.**
   If moved after, the `_trunc_msg is None` and `_trunc_has_tool_calls` edge cases
   become silent failures again.

3. **`_prompt = 0` initialization is load-bearing.** Without it, if `response.usage`
   is None, `_prompt` is undefined and the context-safety check at
   `_remaining = MODEL_CONTEXT_LIMIT - (_prompt or 0) - CONTEXT_SAFETY_MARGIN`
   raises NameError.

4. **`run_agent.py` is read-only by default** (`chmod u-w`). Must `chmod u+w`
   before editing, then `chmod u-w` after. Gateway restart required:
   `sudo hermes gateway restart`.

5. **Backup files exist**: `run_agent.py.bak` and `run_agent.py.bak.20260505003624`
   contain the original code for comparison.

## Constants (local modifications)

| Constant | Value | Original |
|----------|-------|----------|
| `MAX_CONTINUATIONS` | 20 | 3 |
| `MAX_TOTAL_OUTPUT_TOKENS` | 500,000 | none |
| `CONTEXT_SAFETY_MARGIN` | 10,000 | none |
| `NGRAM_SIZE` | 3 | none |
| `REPEAT_WINDOW` | 3 | none |
| `JACCARD_THRESHOLD` | 0.9 | none |
| `MODEL_CONTEXT_LIMIT` | Dynamic: `_config_context_length` or 1,048,576 | 200,000 (hardcoded GLM-5.1) |

**Note**: `MODEL_CONTEXT_LIMIT` was changed from hardcoded 200K to dynamic on 2026-05-06.
It now reads from `self._config_context_length` (set from config.yaml `model.context_length`)
with a 1M fallback. This prevents premature `force_close` for models with larger contexts
(e.g. DeepSeek 1M). See `references/provider-output-token-limits.md` for details.

**Note**: The continuation boost (`ephemeral_max_output_tokens`) is now provider-specific
(2026-05-06): xfyun capped at 8192, other providers at 32768. Previously was a flat 131072
which caused xfyun timeouts. See `references/provider-output-token-limits.md`.

## Verification Commands

```bash
# Check break was removed (should NOT find "break" near line 11266)
sed -n '11264,11268p' /home/simon/.hermes/hermes-agent/run_agent.py

# Check force_close fallback exists
grep -n "force_close fallback" /home/simon/.hermes/hermes-agent/run_agent.py

# Check partial-result return is present
grep -n "Continuation stopped" /home/simon/.hermes/hermes-agent/run_agent.py

# Syntax check
cd /home/simon/.hermes/hermes-agent && python3 -m py_compile run_agent.py && echo OK

# Compare with backup (original code)
diff /home/simon/.hermes/hermes-agent/run_agent.py.bak /home/simon/.hermes/hermes-agent/run_agent.py | head -80
```
