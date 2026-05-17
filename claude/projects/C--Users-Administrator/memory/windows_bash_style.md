---
name: Windows Bash Command Style
description: Avoid backslash-escaped whitespace in Bash commands on Windows to prevent Claude Code safety heuristic prompts
type: feedback
originSessionId: 77858dee-534a-4903-b4ef-e5e92f89b79c
---
Use forward slashes and quoted paths in Bash commands on Windows. Never use backslash-escaped spaces (e.g., avoid `G:\my\ path`).

**Why:** Claude Code has a built-in safety heuristic that detects "backslash-escaped whitespace" in Bash commands and triggers a confirmation prompt that cannot be disabled via permissions.allow. This is especially problematic on Windows where backslash is the path separator.

**How to apply:**
- Use forward slashes: `/g/models/` instead of `G:\models\`
- Quote paths with spaces: `"/g/my models/"` instead of `G:\my\ models`
- Use PowerShell with quoted paths when needed: `powershell -Command "Get-ChildItem 'G:\models\'"`
