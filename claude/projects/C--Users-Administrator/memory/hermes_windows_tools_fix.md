---
name: Hermes Windows Tools Fix
description: Hermes Agent Windows端 browser/terminal/search_files 不可用的根因和修复记录
type: project
originSessionId: 2b74407c-cc89-4095-8c48-2ecd51e76abc
---
## 问题
Hermes Agent 在 Windows 上 browser、terminal、search_files 三个工具全部不可用。

## 根因
1. **browser_tool.py**: `_find_agent_browser()` 只搜索 Unix 路径，没有 Windows Node.js/npm 路径；`_SANE_PATH` 只有 Unix 路径
2. **local.py**: `_SANE_PATH` 只有 Unix 路径；`_make_run_env()` PATH 拼接在 Windows Git Bash 下可能出问题
3. **terminal_tool.py**: `_WORKDIR_SAFE_RE` 不允许 Windows 路径字符（反斜杠、冒号），导致 `C:\Users\...` 这样的 workdir 被拒绝
4. **search_files**: 依赖 terminal 工具，terminal 坏了它也跟着坏

## 修复内容（2026-05-04）
- `browser_tool.py`: 添加 Windows Node.js 路径搜索（APPDATA/npm、ProgramFiles/nodejs）、Git Bash usr/bin 路径、npx fallback；`_SANE_PATH` 区分 Windows/Unix
- `local.py`: `_SANE_PATH` 区分 Windows/Unix；`_make_run_env()` PATH 拼接使用 `os.pathsep` 兼容
- `terminal_tool.py`: `_WORKDIR_SAFE_RE` 支持 Windows 驱动器号（C:\、D:\）和反斜杠

## 方案B（备用）：MCP 浏览器工具
- 在 `.claude.json` 中添加了 `playwright` 和 `chrome-devtools` MCP 服务器
- chrome-devtools 使用 `--headless --isolated` 模式

## lightpanda 无头浏览器
- 安装在 WSL2 Ubuntu: `/usr/local/bin/lightpanda`
- CDP 服务器模式: `lightpanda serve --host 127.0.0.1 --port 9222`
- Windows 端可通过 localhost:9222 访问（WSL2 自动转发）
- **注意**: lightpanda 没有原生 Windows 二进制，只能通过 WSL2/Docker 运行

## agent-browser
- 全局安装在 `E:\NodePackages\agent-browser.cmd`
- Chromium 已通过 `agent-browser install` 下载
- 已将 `E:\NodePackages` 添加到用户 PATH（需重启终端生效）

## How to apply:
- 如果 Hermes 报 browser 不可用，检查 agent-browser 是否在 PATH（`E:\NodePackages`）
- 如果 terminal 无输出，检查 Git Bash 是否在 `C:\Git\bin\bash.exe`
- lightpanda CDP 服务器需要手动启动：`wsl.exe -d Ubuntu -e bash -lic 'lightpanda serve --host 127.0.0.1 --port 9222 &'`
