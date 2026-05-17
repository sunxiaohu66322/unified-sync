---
name: everything-mcp-setup
description: Everything MCP服务器配置：HTTP端口54321、用户态运行、开机自启VBS脚本
metadata: 
  node_type: memory
  type: project
  originSessionId: 6428d5a2-093b-4806-b55f-bd26e6d82d91
---

Everything (voidtools) MCP 服务器已配置完成，Claude Code 可通过 `everything_search` MCP 工具进行毫秒级文件搜索。

## 配置要点

- **HTTP 服务端口**: 54321（ini 中 `http_server_enabled=1`, `http_server_port=54321`）
- **ini 位置**: `%APPDATA%\Everything\Everything.ini`（`app_data=1`）
- **数据库位置**: `K:\Everything.db`（ini 中 `db_location=K:\`）
- **运行模式**: 用户态（非服务模式），需管理员权限才能读 NTFS MFT
- **开机自启**: `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\Everything.vbs` — 用 Shell.Application.ShellExecute runas 启动，避免 UAC 弹窗
- **MCP 注册**: `claude mcp add --scope user everything-search -- node D:/Users/Administrator/everything-mcp/dist/index.js`
- **MCP 代码**: `D:/Users/Administrator/everything-mcp/`（Josephur/everything-mcp，HTTP 方案）

## 排坑记录

- **服务模式不支持 HTTP**: Everything 服务（-svc）以 SYSTEM 运行，SYSTEM 的 AppData 下没有 Everything.ini，导致 HTTP 服务不启动。改用用户态 + 管理员权限运行。
- **索引重建耗时**: 8 个 NTFS 卷索引需要 2-3 分钟，内存峰值 2.3GB，完成后回落到 ~1.3GB。开机后需等索引完成才能搜索。
- **db.tmp 残留**: `K:\Everything.db.tmp` 是上次崩溃的残留文件，不影响新索引。
- **es.exe 下载**: voidtools 网站直接链接返回 HTML，需下载 zip 版本 `ES-1.1.0.28.x64.zip` 再解压。

## CLAUDE.md 指令

已添加到全局 CLAUDE.md：**强制优先使用 everything_search MCP 工具搜索文件**，Grep/Glob/Bash 仅作为后备。