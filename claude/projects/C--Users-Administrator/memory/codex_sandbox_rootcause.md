---
name: CodexSandbox Root Cause
description: CodexSandbox幽灵账户和Administrator被篡改的根源：OpenAI Codex CLI的Windows sandbox机制
type: project
originSessionId: bdb1b734-5b2f-4dfc-8f4d-f1500c602d2f
---
# CodexSandbox 幽灵账户根源排查结果

## 根源确认
**OpenAI Codex CLI** 的 Windows sandbox 机制是创建 CodexSandboxOffline/CodexSandboxOnline 幽灵账户的根源。

### 证据链
1. `codex-windows-sandbox-setup.exe` 在安装时自动创建两个本地账户
2. `C:\Users\Administrator\.codex\.sandbox\sandbox.log` 记录了完整的创建过程（2026-03-24）
3. `C:\Users\Administrator\.codex\.sandbox\setup_marker.json` 明确记录了账户名
4. `C:\Users\Administrator\.codex\.sandbox-secrets\sandbox_users.json` 存储了加密密码
5. `config.toml` 中 `[windows] sandbox = "elevated"` 是触发开关
6. 安全事件日志显示 SYSTEM (S-1-5-18) 每2分钟重置 Administrator 密码——这是 Codex sandbox 的"自愈"机制

### Administrator 被篡改的机制
Codex sandbox 在 elevated 模式下会：
- 创建受限的 CodexSandbox 账户来隔离代码执行
- 修改 Administrator 密码策略（强制密码、禁用空密码登录）
- UltraVNC 的预配置策略进一步加固了密码要求

## 已执行的修复
1. `config.toml` 中 `sandbox = "elevated"` → `sandbox = "off"`
2. `codex-windows-sandbox-setup.exe` → 重命名为 `.disabled`
3. 删除 `.codex/.sandbox` 和 `.codex/.sandbox-secrets` 目录
4. 删除 CodexSandbox 防火墙规则
5. 删除 CodexSandboxOffline/Online 账户
6. 恢复 Administrator：激活+空密码+永不过期
7. 注册计划任务 `CodexSandboxMonitor` 每5分钟监控并自动删除幽灵账户

## 防复发措施
- Codex config.toml sandbox=off 阻止 sandbox 机制启动
- sandbox-setup.exe 已 .disabled 阻止账户创建
- 监控计划任务自动删除任何重新出现的账户