---
name: Windows 107 Host Path Convention
description: When user provides Windows-style paths (C:\, D:\), it means working on the local 107 machine directly — no SSH needed
type: feedback
originSessionId: e410e130-ebb7-4681-9920-cda201f037ac
---
When user sends Windows-style paths like `D:\SimonApp\...` or `C:\Python311\...`, they are referring to the local machine (107). Do NOT SSH to another server — work directly on the local filesystem.

**Why:** The user is running Claude Code on the 107 Windows machine itself. Windows paths indicate local operations.

**How to apply:** Use local file tools (Read, Edit, Grep, Glob, Bash) directly on the Windows paths provided. Never attempt SSH for these paths.