# Hermes Plugin Hooks API Reference

Key hooks for building Hermes plugins. Source: `hermes_cli/plugins.py` + `run_agent.py`.

## Available Hooks

| Hook | Fires When | Return Value |
|------|-----------|--------------|
| `pre_tool_call` | Before tool execution | `{"action": "block", "message": "..."}` to block |
| `post_tool_call` | After tool execution | Ignored (observer only) |
| `pre_llm_call` | Before each LLM API call | `{"context": "..."}` to inject into user message, `{"model": "..."}` to override model |
| `post_llm_call` | After LLM API call | Ignored (observer only) |
| `on_session_start` | Brand-new session created (NOT on resume!) | Ignored |
| `on_session_end` | Session ends | Ignored |
| `on_session_finalize` | Session finalized | Ignored |
| `on_session_reset` | `/new` command | Ignored |
| `pre_gateway_dispatch` | Before gateway dispatches message | `{"action": "skip"}` to drop, `{"action": "rewrite", "text": "..."}` to replace |
| `pre_api_request` | Before API request | Ignored |
| `post_api_request` | After API request | Ignored |

## Critical Pitfalls

### 1. `on_session_start` does NOT fire on resume

`on_session_start` only fires when `_cached_system_prompt is None` AND no `stored_prompt` exists in the session DB. When resuming a session (`hermes --resume`), the stored system prompt is reused, so the hook is **skipped**.

**Solution**: Use `pre_llm_call` with a `_context_injected` flag to inject context on the first LLM call of any agent instance, regardless of whether it's a new or resumed session.

### 2. `pre_llm_call` context injection

Return `{"context": "text"}` or a plain string to inject context into the **user message** (not system prompt). This preserves the prompt cache prefix. Context is ephemeral — not persisted to session DB.

```python
def _on_pre_llm_call(session_id="", is_first_turn=False, **_):
    # Only inject once per agent instance
    if _context_injected:
        return None
    _context_injected = True
    return {"context": "Your context here"}
```

### 3. `is_first_turn` is unreliable for resume

`is_first_turn = not bool(conversation_history)`. On resume, conversation_history is populated from the DB, so `is_first_turn=False`. Use your own flag instead.

### 4. `post_tool_call` signature

```python
def _on_post_tool_call(
    tool_name: str = "",
    args: Optional[Dict[str, Any]] = None,
    result: Any = None,
    task_id: str = "",
    session_id: str = "",
    tool_call_id: str = "",
    **_: Any,
) -> None:
```

`args` is the parsed tool arguments dict. `result` is the tool's return value (string for most tools).

### 5. Plugin registration

```python
def register(ctx) -> None:
    ctx.register_hook("post_tool_call", _on_post_tool_call)
    ctx.register_hook("pre_llm_call", _on_pre_llm_call)
```

### 6. Plugin manifest (plugin.yaml)

```yaml
name: my-plugin
version: 1.0.0
description: "What it does"
author: "Author"
hooks:
  - post_tool_call
  - pre_llm_call
```

### 7. Enabling plugins

Add to `~/.hermes/config.yaml`:
```yaml
plugins:
  enabled:
    - my-plugin
```

### 8. Module-level state is per-process

Global variables in `__init__.py` are shared across all sessions in the same process (gateway mode). Use `session_id` as key for per-session state, and thread locks for concurrent access.
