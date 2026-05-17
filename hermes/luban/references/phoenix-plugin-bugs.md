# Phoenix V5 Plugin Runtime Bugs & Fixes

Plugin: `~/.hermes/plugins/phoenix-full/__init__.py`

## Bug 1: TokenTracker.track() does not exist ✅ FIXED

**Error**: `'TokenTracker' object has no attribute 'track'`

**Cause**: Plugin called `px.token_tracker.track(model=..., prompt_tokens=..., completion_tokens=...)` but `TokenTracker` class (at `~/.hermes/phoenix/security/token_tracker.py`) only has `record()` method with signature `record(self, model: str, input_tokens: int, output_tokens: int)`.

**Fix**: Changed to `px.token_tracker.record(model=..., input_tokens=..., output_tokens=...)`

**Location**: `__init__.py` line ~263

## Bug 2: deep_compactor.should_compress() expects list, got int ✅ FIXED

**Error**: `'int' object is not iterable`

**Cause**: `_on_pre_api_request` called `px.deep_compactor.should_compress(approx_tokens)` where `approx_tokens` is an int. But `DeepCompactor.should_compress(messages: list)` expects a list of message dicts.

**Fix**: Removed the call from `pre_api_request`. Added deep compression check in `pre_llm_call` where `conversation_history` is available. Currently detection+logging only — plugin hooks cannot modify the messages list (architecture limitation).

**Location**: `__init__.py` line ~205 (removed), ~134 (new check in pre_llm_call)

## Bug 3: plugin.yaml version mismatch ✅ FIXED

**Fix**: Updated plugin.yaml to version 5.0.0 with all 9 hooks: `pre_llm_call, post_llm_call, pre_api_request, post_api_request, on_session_start, on_session_end, on_session_finalize, on_session_reset, pre_gateway_dispatch`

## Bug 4: Route decision not affecting model selection ✅ FIXED (2026-05-06)

**Root cause**: Two-part problem:
1. Phoenix plugin `_on_pre_llm_call` returned only `{"context": "..."}`, never included `model` field
2. Hermes `run_agent.py` pre_llm_call handler only consumed `context` key from hook results

**Fix (two files)**:
1. **Phoenix plugin** (`__init__.py`): After route decision, if `decision.model != current_model`, set `_route_model = decision.model` and include `"model": _route_model` in return dict
2. **Hermes core** (`run_agent.py` line 10463): Added 8 lines to consume `model` field from `pre_llm_call` results (mirrors existing `pre_api_request` model override logic)

**Verification**: After restart, search logs for `pre_llm_call hook model override: X -> Y`

**Important**: `run_agent.py` is read-only by default (`chmod u-w` after editing)

## Bug 5: 鲁班默认模型 model="sonnet" 导致超时 ✅ FIXED (2026-05-06)

**Fix**: `DEFAULT_MODEL = os.environ.get("LUBAN_MODEL", "astron-code-latest")` in core.py. 6 hardcoded `"sonnet"` replaced. `_run` method uses `effective_model = model or LUBAN_CONFIG["default_model"]`, omits `--model` flag when empty. `LUBAN_MODEL` env var as emergency override.

**Locations**: core.py lines 84, 292, 342, 612, 640, 652, 667

## Architecture Finding: Plugin Hook Model Override Chain

```
Phoenix route decision → plugin returns {"model": "xxx"} →
Hermes pre_llm_call handler reads model field → self.model = new_model →
Next API call uses new model
```

This works for `pre_llm_call` (new, 2026-05-06) and `pre_api_request` (existing). Both hooks can return `{"model": "new-model"}` to override.

## Architecture Limitation: Compression via Hooks

**Deep compression**: `pre_llm_call` has `conversation_history` and can detect when compression is needed, but CANNOT modify the messages list. Only Hermes core can do that. Current implementation: detect + log only.

**Micro compression**: No hook receives tool result content. Would need Hermes core integration.

**Solution needed**: Hermes should support a `compressed_messages` field in hook return values, similar to how `model` override works.

## Key Data Formats

- `facts.json`: `{"facts": [{"content": "...", "category": "...", "importance": N}], "corrections": []}`
- `memory_l2.json`: `{"category": ["item1", "item2"]}` — dict of string lists, NOT list of dicts
- `self_wiring_kg.json`: `{"entities": [{"name": "...", "type": "..."}], "relations": []}`
- `extracted_memories.json`: `[]` (empty list)

## Verification Commands

```bash
# Check plugin loading in logs
grep "phoenix_full" ~/.hermes/logs/agent.log | tail -20

# Check route model override working
grep "pre_llm_call hook model override" ~/.hermes/logs/agent.log | tail -5

# Check Phoenix loads OK
python3 -c "import sys; sys.path.insert(0,'~/.hermes/phoenix'); from phoenix import Phoenix; px=Phoenix(); print('route:', hasattr(px,'route'), 'evolve:', hasattr(px,'evolve'))"

# Check plugin runtime errors
grep "phoenix_full.*error\|phoenix_full.*failed" ~/.hermes/logs/agent.log | tail -10

# Check deep compression detection
grep "deep compression triggered" ~/.hermes/logs/agent.log | tail -5
```
