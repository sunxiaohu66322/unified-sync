# Hermes Terminal Tool Execution Pipeline

Reference for anyone extending the terminal tool — adding output filters,
command rewrites, pre/post hooks, or integrating external tools like RTK.

## Call Chain (Foreground)

```
LLM tool_call("terminal", command="git status")
  → model_tools.py: handle_function_call()
    → tools/terminal_tool.py: terminal_tool(command="git status")
      → env.execute(command="git status", timeout=180)
        → tools/environments/base.py: BaseEnvironment.execute()
          → _prepare_command(command)  # sudo transform only
          → _wrap_command(exec_command, cwd)
          → _run_bash(wrapped, login=False, timeout=180)
            → subprocess.Popen([bash, "-c", cmd], stdout=PIPE, stderr=STDOUT)
          → _wait_for_process(proc, timeout)
          → _update_cwd(result)
        → return {"output": str, "returncode": int}
      → plugin output seam (foreground terminal output canonicalization)
      → truncation (if output > threshold)
      → return JSON to LLM context
```

## Call Chain (Background)

```
terminal_tool(command="...", background=True)
  → process_registry.spawn_local(command, cwd, ...)
    → subprocess.Popen(command, ...)  # tracked process
  → return {"session_id": ..., "pid": ..., "exit_code": 0}
```

## Key Extension Points

### 1. `_prepare_command()` in `base.py` (line ~718)

Currently only handles sudo password injection via `_transform_sudo_command()`.
This is the natural place to add command rewriting (e.g., `git status` → `rtk git status`).

```python
def _prepare_command(self, command: str) -> tuple[str, str | None]:
    cmd, sudo_stdin = _transform_sudo_command(command)
    # EXTENSION POINT: command rewriting goes here
    return cmd, sudo_stdin
```

**Pros**: Single point, affects all environments (local/docker/ssh/modal).
**Cons**: Modifies core code; must not break sudo transform chain.

### 2. Plugin output seam in `terminal_tool.py`

After `env.execute()` returns, foreground output passes through a plugin
canonicalization seam before truncation. This is where output filtering
(e.g., piping through `rtk filter`) could be inserted.

```python
# In terminal_tool.py, after result extraction:
output = result.get("output", "")
# Plugin seam: plugins receive full output before truncation
```

**Pros**: Non-invasive, plugin-compatible.
**Cons**: RTK currently has no stdin-pipe filter mode (only wraps command execution).

### 3. `_make_run_env()` / PATH injection in `local.py`

The `_make_run_env()` function builds the environment dict for `subprocess.Popen`.
Injecting a wrapper directory at the front of PATH would transparently redirect
commands without modifying any Hermes code.

```bash
# Wrapper directory: ~/.local/bin/rtk-wrappers/
~/.local/bin/rtk-wrappers/git    → #!/bin/bash\nrtk git "$@"
~/.local/bin/rtk-wrappers/pytest → #!/bin/bash\nrtk pytest "$@"
```

**Pros**: Zero code changes, uses existing PATH mechanism.
**Cons**: 
- Must not wrap shell builtins (cd, echo, export)
- `bash -c` non-interactive mode: aliases don't work, but PATH-based scripts do
- Need to validate RTK doesn't break command semantics (e.g., `git clone`)

### 4. `env_passthrough` config option

`config.yaml` has `terminal.env_passthrough: []` — env vars to pass to
subprocess. Could inject `RTK_ENABLED=1` and use a bashrc/profile hook.

**Limitation**: Only passes existing env vars, doesn't set new ones.

## What RTK's PreToolUse Hook Does (And Why It Doesn't Work Here)

RTK for Claude Code uses a `.claude/settings.json` PreToolUse hook:
```json
{
  "hooks": {
    "PreToolUse": [{"command": "rtk hook pre-tool-use", "matcher": "Bash"}]
  }
}
```

This intercepts Bash tool calls BEFORE execution and rewrites the command.
Hermes has **no equivalent hook mechanism** — `terminal_tool()` dispatches
directly to `env.execute()` with no pre-execution interception layer.

## Token Savings Realism Check

| Source | RTK Can Optimize? | Notes |
|--------|-------------------|-------|
| `terminal()` git/test/lint commands | ✅ Yes (60-90%) | Main value proposition |
| `read_file` / `search_files` / `patch` | ❌ No | Built-in file tools, don't go through terminal |
| `execute_code` | ❌ No | Sandboxed Python, separate tool |
| `web_search` / `web_extract` | ❌ No | Separate toolset |
| Context compression | ⚠️ Overlap | Hermes already compresses at ~50% threshold |

**Estimated real coverage**: ~30-40% of total token consumption in a typical
coding session (git + test commands). The file tools that consume the most
tokens are invisible to RTK.

## RTK Integration Verdict (2026-05-08)

**Not recommended for deep integration** at this time:
1. RTK doesn't natively support Hermes (12 tools supported, Hermes not among them)
2. No stdin-pipe filter mode — RTK only wraps command execution, can't post-process output
3. Hermes built-in file tools are the bigger token consumers and RTK can't touch them
4. Current xfyun ~800 token output cap is the real bottleneck (input-side noise is secondary)
5. Hermes already has context compression (`compression.enabled`, threshold 0.50)

**If revisiting**: Check if RTK adds `rtk filter` (stdin pipe mode) or Hermes
native support. The PATH-wrapper approach (option 3 above) is the lowest-risk
way to experiment without code changes.
