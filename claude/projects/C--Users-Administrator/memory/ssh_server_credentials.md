---
name: SSH Server Credentials
description: 192.168.0.194 SSH登录用户名是simon，不是root
type: feedback
originSessionId: f236db3f-1f20-4212-a249-0d99619e9245
---
SSH到192.168.0.194必须用 `simon` 用户，不能用 `root`。root密码认证会被拒绝。

**Why:** 服务器禁用了root的SSH密码登录，simon用户有sudo权限可以执行root命令。
**How to apply:** 所有 `ssh root@192.168.0.194` 改为 `ssh simon@192.168.0.194`，需要root权限时加 `sudo`。
