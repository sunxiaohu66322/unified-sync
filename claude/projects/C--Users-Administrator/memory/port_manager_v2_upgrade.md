---
name: Port Manager Windows v2 Upgrade
description: 端口管理器 v2 升级记录：防护模式、AI协商、自动巡逻、批量注册
type: project
originSessionId: 9e34473c-47bf-4cc3-a3d3-735765fe99c9
---
端口管理器 (port-manager-windows) 从 v1 升级到 v2，路径 `C:\Users\Administrator\port-manager-windows\server.js`，端口 18801。

**Why:** 用户要求"强制性管理所有端口"，防止 AI 和服务随意占用端口。核心需求是 AI 先问端口能不能用，不能用就换一个。

**新增功能：**
- `/api/check-available/:port` — AI 查询端口可用性，被占用时返回原因和建议替代端口
- `/register` 增加冲突检测 — 端口被占时返回 409 + suggestedPort
- `/guard/enable` `/guard/disable` `/guard/status` `/guard/alerts` — 防护模式（自动巡逻扫描未注册端口）
- `/api/apply-scan` — 批量注册扫描结果
- `/api/update-tags` `/api/toggle-pin` `/api/update-desc` `/api/report-error` `/api/clear-error` — 辅助管理
- Web UI：防护状态栏、巡逻告警栏、一键登记、标签/置顶/描述编辑

**How to apply:** 不用防火墙，只做登记+告警。AI 通过 `/api/check-available/` 先问再用。