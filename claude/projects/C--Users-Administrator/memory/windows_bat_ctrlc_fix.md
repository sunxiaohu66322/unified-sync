---
name: Windows Bat Ctrl+C Signal Isolation
description: Windows批处理脚本中运行交互式/长驻进程时Ctrl+C信号传播导致"终止批处理操作吗(Y/N)?"的修复方案
type: feedback
originSessionId: 4412df7c-0a81-4b3e-ac2e-de6ecf50fb9f
---
## 规则：Windows .bat 文件中运行长驻进程必须做信号隔离

**问题**：Windows 批处理脚本（.bat）中运行交互式或长驻进程（python server、node、claude CLI）时，Ctrl+C 信号会传播到父 cmd.exe，触发"终止批处理操作吗(Y/N)?"提示。按 Y 会终止整个批处理，导致 Hermes 系统意外关闭。

**Why**：Windows cmd.exe 的 Ctrl+C 信号处理机制——信号会传播到整个进程树中的所有控制台进程，包括父 cmd.exe。cmd.exe 收到信号后会询问是否终止当前批处理。

**How to apply**：所有运行交互式/长驻进程的 .bat 文件，在 `@echo off` 后加信号隔离头：

```batch
@echo off
:: 信号隔离：在独立进程中运行，防止 Ctrl+C 传播导致"终止批处理操作吗"提示
if "%~1"=="" (
    start "窗口标题" /wait "%~f0" noguard
    exit /b
)
```

原理：`start` 命令创建独立进程，Ctrl+C 不会传播回原 cmd.exe。`/wait` 保持行为不变（等待子进程退出）。`%~f0` 是当前脚本自身路径，`noguard` 是任意参数，防止无限递归。

**已修复的文件（2026-05-04）**：
1. `C:\Users\Administrator\鲁班.bat`
2. `C:\Users\Administrator\Desktop\Claude Code.bat`
3. `C:\Users\Administrator\start_webui_no_auth.bat`
4. `C:\Users\Administrator\start_hindsight.bat`
5. `C:\Users\Administrator\.hermes-web-ui\start_webui.bat`
6. `C:\Users\Administrator\.hermes-web-ui\start_no_auth.bat`
7. `C:\Users\Administrator\.hermes-web-ui\start_hermes3_no_auth.bat`
8. `C:\Users\Administrator\.hermes\start_all_services.bat`
9. `C:\Users\Administrator\port-manager-windows\start.bat`

## 额外修复：Hermes hook 路径问题

**问题**：`config.yaml` 中 hook 用相对路径 `python .hermes/hindsight_memory.py`，当 Hermes 工作目录在 `D:\Users\Administrator\HermesRPG\hermes-windows\` 时，路径解析到 D 盘，文件不存在，导致 `FileNotFoundError`。

**修复**：改用 `~` 路径 `python ~/.hermes/hindsight_memory.py`。Hermes 的 shell_hooks.py 用 `os.path.expanduser()` 展开 `~`，正确解析到 `C:\Users\Administrator\.hermes\`。

**注意**：不能用 `%USERPROFILE%`——Hermes 用 `subprocess.run(shell=False)` 执行 hook，Windows 环境变量不会被展开。
