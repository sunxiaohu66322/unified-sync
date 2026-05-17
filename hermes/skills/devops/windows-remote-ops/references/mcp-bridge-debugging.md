# MCP Bridge 调试记录 (2026-05-05)

## 问题1: Bridge崩溃循环

**症状**: Bridge日志每4秒重复 "starting → shutting down"，NSSM watchdog反复拉起

**根因**: 端口9120被旧进程占用。`Restart-Service` 杀了主进程但子进程/僵尸进程仍占端口。
FastAPI绑定 `0.0.0.0:9120` 时报 `[Errno 10048] error while attempting to bind`，然后触发shutdown。

**修复**:
1. Stop-Service停NSSM
2. `netstat -aon | findstr :9120 | findstr LISTENING` 找PID
3. `taskkill /F /PID <pid>` 杀残留进程
4. Start-Service重启

**预防**: Bridge代码应加 SO_REUSEADDR 或启动前检查端口。

## 问题2: Playwright MCP找不到Chrome

**症状**: `browser_navigate` 返回 "Chromium distribution 'chrome' is not found at ...chrome.exe"

**根因**: 3号Windows没装Chrome浏览器。Playwright MCP默认使用 `chrome` distribution。

**修复**: `npx playwright install chrome` → 安装到 C:\Program Files\Google\Chrome\Application\chrome.exe

## 问题3: hermes chat SSH崩溃

**症状**: `ssh ... "hermes chat -q ..."` 报 `prompt_toolkit.output.win32.NoConsoleScreenBufferError: No Windows console found`

**根因**: SSH会话没有Windows控制台(console screen buffer)，prompt_toolkit的Win32Output初始化失败。
设置 `PROMPT_TOOLKIT_NO_CUI=1` 无效，因为hermes CLI内部仍调用 `_cprint` → `_pt_print`。

**临时方案**: 不通过SSH调hermes chat，改用MCP Bridge API直接操控浏览器。
**长期方案**: 需要hermes CLI加 `--no-tui` 或 `--plain-output` 模式，绕过prompt_toolkit。

## 问题4: Playwright MCP超时

**症状**: Bridge调用 `browser_navigate` 超时(30s)

**根因**: 之前的浏览器实例未关闭，Playwright MCP尝试连接已有实例但卡住。
重启Bridge服务后首次调用也可能慢(需要启动浏览器进程)。

**修复**: 重启Bridge服务，或先调 `browser_close` 关闭旧实例。

## 问题5: SSH中PowerShell变量和后台符

**症状1**: PowerShell `$_` 变量被bash解析为空
**症状2**: `&` 后台符被Hermes terminal工具拒绝

**修复**:
- 避免在SSH命令中使用PowerShell管道变量，改用cmd原生命令
- 不用 `&` 连接多条命令，分步执行
- JSON数据通过SCP传文件再用 `curl -d @file` 避免引号转义地狱
