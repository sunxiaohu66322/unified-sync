---
name: codex-windows-sandbox-fix
description: Codex CLI Windows沙箱导致PowerShell ConstrainedLanguage模式的根因和修复方案
metadata: 
  node_type: memory
  type: project
  originSessionId: 1b505cd1-272d-4252-b1ef-f6b517eb22be
---

# Codex Windows 沙箱 ConstrainedLanguage 修复

## 根因
Codex CLI v0.130.0 的 Windows 沙箱使用 **write-restricted token**（受限令牌）执行命令。
Windows 安全机制会在 restricted token 下自动将 PowerShell 降级为 **ConstrainedLanguage** 模式。
这导致 Codex 的 shell 工具、apply_patch 等频繁失败，模型不断重试，表现为"做了一半卡住"。

验证方法：
```bash
# 正常 PowerShell → FullLanguage
powershell -Command '$ExecutionContext.SessionState.LanguageMode'
# 输出: FullLanguage

# Codex 沙箱下 → ConstrainedLanguage
codex sandbox windows -- powershell -Command '$ExecutionContext.SessionState.LanguageMode'
# 输出: ConstrainedLanguage
```

## 修复方案（已实施）
在 `~/.codex/config.toml` 中设置：
```toml
sandbox_mode = "danger-full-access"
```

这会让 Codex **不使用任何沙箱**，命令直接以当前用户权限运行（FullLanguage）。
代价：失去了文件写入限制和网络限制的保护层。

## 替代方案
1. **WSL2 模式**：Codex 在 WSL2 下使用 Linux 沙箱（bwrap+seccomp），不存在 ConstrainedLanguage 问题。
   本机已安装 Ubuntu WSL2，可在 VS Code 中设置 `chatgpt.runCodexInWindowsSubsystemForLinux: true`。
2. **Elevated 沙箱**：`[windows] sandbox = "elevated"` 使用 CodexSandboxOffline/Online 用户+防火墙，
   但仍使用 restricted token，PowerShell 仍然是 ConstrainedLanguage。

## 关键文件
- 配置: `~/.codex/config.toml`
- Codex 二进制: `/e/NodePackages/node_modules/@openai/codex/node_modules/@openai/codex-win32-x64/vendor/x86_64-pc-windows-msvc/codex/codex.exe`
- 沙箱设置: `codex-windows-sandbox-setup.exe`
- 命令执行器: `codex-command-runner.exe`

## Why: Codex的Windows沙箱用restricted token，Windows自动把PowerShell降级为ConstrainedLanguage，导致.NET方法调用和属性设置被拒绝
## How to apply: 如果Codex又出现"做了一半卡住"的问题，检查config.toml中sandbox_mode是否为danger-full-access