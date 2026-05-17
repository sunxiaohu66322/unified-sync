---
name: skills-manager-web-setup
description: Skills Manager v1.19.2 Web版部署完成：4平台(Claude Code/Codex/Hermes/OpenClaw)，服务器24200+24202，SSH隧道访问
metadata: 
  node_type: memory
  type: project
  originSessionId: 8c6e5f05-baa0-4579-a2c9-198d099253bc
---

Skills Manager v1.19.2 (xingkongliang/skills-manager) 已替换旧版 iamzhihuix/skills-manage v0.10.0。

**部署架构**：
- 服务器 192.168.0.194: Vite前端(24200) + Python Flask API(24202)
- Windows 107: 通过 SSH隧道访问（`ssh -f -N -L 24200:localhost:24200 -L 24202:localhost:24202 simon@192.168.0.194`）
- 直接网络访问被nftables防火墙阻断，SSH隧道是唯一通路

**4个平台**：Claude Code(~/.claude/skills, 107个技能), Codex(~/.agents/skills, 2个技能), Hermes(~/.hermes/skills, 170个技能, recursive_scan=true), OpenClaw(~/.openclaw/skills, 未安装)

**关键改动**：
1. `src/lib/tauri.ts` — HTTP fallback模式：isTauriRuntime()检测+httpInvoke/httpInvokeGet+GET/DELETE命令映射
2. `api_server.py` (1025行) — Python Flask覆盖96个invoke命令，含24个query-param别名路由
3. `src/hooks/useDragWindow.ts` — web模式no-op stub
4. listen/unlisten导入改为从tauri.ts wrapper而非@tauri-apps/api/event
5. vite.config.ts — host 0.0.0.0, port 24200, proxy /api→24202

**Systemd服务**：
- skills-manager-api.service (enabled, running)
- skills-manager-web.service (enabled, running)
- 旧版 skills-manage-api/web 已disabled

**Why**: 旧版功能不完整，新版v1.19.2更成熟但纯Tauri桌面应用，需加HTTP fallback才能在无Rust环境的服务器运行
**How to apply**: 访问 http://localhost:24200（需SSH隧道），所有API通过 http://localhost:24202/api

**待完成**：GitHub私有仓库同步配置、Windows本地对接、旧目录清理