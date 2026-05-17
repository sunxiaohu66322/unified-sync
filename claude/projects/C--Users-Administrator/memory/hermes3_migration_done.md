---
name: Hermes3 Migration Completed
description: Hermes 3 降级为工具节点完成记录，迁移内容、备份配置、验证结果
type: project
originSessionId: abf30bd6-1dd3-464c-8b1b-9d725e64a50f
---
## 迁移完成 (2026-05-04)

### 已迁移到 Hermes 1 的资产
1. **deepseek-adversary** 技能 → `/home/simon/.hermes/skills/ai/deepseek-adversary/`
2. **adversarial-ai-collaboration** 技能 → `/home/simon/.hermes/skills/autonomous-ai-agents/adversarial-ai-collaboration/`
3. **hermes-luban-collaboration** 技能 → `/home/simon/.hermes/skills/hermes-luban-collaboration/`
4. **electronic-court** 技能 → `/home/simon/.hermes/skills/electronic-court/`
5. **deepseek_adversary.py** 脚本 → `/home/simon/.hermes/scripts/deepseek_adversary.py`
6. **记忆合并** → Hermes 3 独有条目追加到 Hermes 1 MEMORY.md
7. **DeepSeek 路由** → Phoenix config.json 新增 adversarial 路由 + DeepSeek provider

### Hermes 1 已有的（无需迁移）
- DEEPSEEK_API_KEY 已在 .env 中
- Phoenix Daemon 运行正常 (port 8643)
- Gateway 运行正常 (port 8642)
- 完整的模型路由矩阵

### 备份系统
- 脚本: `/home/simon/.hermes/scripts/backup_to_win.sh`
- 方式: tar + scp 到 Windows `D:\hermes_backup\hermes_backup_latest.tar.gz`
- 频率: 每6小时 (crontab `0 */6 * * *`)
- 内容: memories, skills, phoenix/data, scripts, config.yaml, .env, CLAUDE.md, phoenix/config.json
- 首次备份: 3.19MB, 2026-05-04 12:25

### Hermes 3 降级操作
- HermesServices.vbs → 移到 Startup\Disabled-Hermes3\
- start_change_watcher.vbs → 移到 Startup\Disabled-Hermes3\
- HermesDashboard 计划任务 → Disabled
- HermesSync 计划任务 → Disabled
- auto_save.py 进程 → 已停止
- agent_bridge.py 进程 → 已停止
- 已迁移的4个技能目录 → 已删除

### 保留在 Windows 端的工具层
- Claude Code CLI
- MCP: playwright, chrome-devtools, MiniMax, firecrawl, mcpbrowser
- 本地 PowerShell/Bat 脚本
- 备份接收: D:\hermes_backup\

### 验证结果
- DeepSeek API 从 Hermes 1 调用: OK (PING_OK)
- DeepSeek 对弈模拟: OK (562 tokens, 完整攻击报告)
- Phoenix Daemon: OK (uptime 0.2h, mode normal)
- Gateway: OK (port 8642)
- 备份推送: OK (3.19MB 到 Windows)
