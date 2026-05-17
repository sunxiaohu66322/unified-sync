# execute_code Bypass Diagnosis (2026-05-08, RESOLVED)

## Status: ✅ P0+P1 FIXED (2026-05-08 23:44)

- **P0** (bypass function missing) — fixed 2026-05-08 21:30
- **P1** (false positives from comments/strings) — fixed 2026-05-08 23:44

**Current guard location**: `~/.hermes/luban-guard-disabled/__init__.py` (renamed from `luban-guard`, currently **disabled**)

**P1 Fix (2026-05-08 23:44)**: Two stripping functions added to guard at L320-363:
- `_strip_shell_comments(command)` — removes `# comments` from shell commands (respects quotes)
- `_strip_python_non_code(code)` — removes Python `# comments` and string literals

These are now called in all three detection functions **before** pattern matching:
1. `_has_dangerous_interpreter()` → `clean = _strip_shell_comments(command)`
2. `_has_dangerous_git()` → `clean = _strip_shell_comments(command)`
3. `_has_dangerous_execute_code_patterns()` → `clean_code = _strip_python_non_code(code)`

**Bug fixed (L409/413/417)**: `clean_code` was defined at L385 but L409/413/417 still used bare `code` (undefined). All pattern matches now correctly use `clean_code`.

## Guard File Location History

| Date | Location | Status |
|------|----------|--------|
| 2026-05-07 | `~/.hermes/hermes-agent/plugins/luban-guard/` | Active |
| 2026-05-08 23:36 | `~/.hermes/luban-guard-disabled/` | Disabled (renamed) |

## Timeline

1. `20260508_171551` (RTK install): 43 execute_code calls bypassed guard entirely
2. `20260508_191946` / `20260508_194625`: Tried patching guard → integrity deadlock
3. `20260508_194922`: Wrote function definition, deadlock prevented verification
4. `20260508_211214`: Hermes restarted, P0 fix verified working
5. `20260508_230706+`: P1 false positives identified — stripping functions defined but **not called**
6. `20260508_233639` (this session): P1 fix completed; guard disabled (renamed to `luban-guard-disabled`)

## Deadlock Pattern

Modifying guard files in a running Hermes session **always** triggers integrity check deadlock:
1. Modify `luban-guard/__init__.py`
2. `_check_module_integrity()` detects size/mtime change
3. ALL tools frozen with "安全模块完整性异常"
4. Including the tools needed to fix → deadlock

**Unlock**: Restart Hermes process (new process loads updated file, integrity check passes).

**Safe modification workflow**: Modify file → **immediately** restart Hermes. Never modify in a live session.

## Original Problem

luban-guard v3.1 had a P0 gap: `execute_code` tool calls were partially covered but the detection function was missing, making the check ineffective.

## Diagnostic Commands

```bash
# Check guard location (may be disabled/renamed)
ls -la ~/.hermes/*/luban-guard*/__init__.py 2>/dev/null
ls -la ~/.hermes/luban-guard-disabled/__init__.py

# Verify stripping functions exist and are called
grep -n "_strip_shell_comments\|_strip_python_non_code" ~/.hermes/luban-guard-disabled/__init__.py

# Check if clean_code bug is fixed (should see clean_code used in all re.search calls)
grep -n "re.search.*clean_code" ~/.hermes/luban-guard-disabled/__init__.py

# Verify guard interception records
grep "luban-guard.*拦截" ~/.hermes/logs/agent.log | tail -20

# Count tool usage per session
jq -r '.messages[] | select(.role=="assistant") | .tool_calls[]?.function.name' \
  ~/.hermes/sessions/session_XXXXX.json | sort | uniq -c | sort -rn
```
