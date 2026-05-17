---
name: unified-sync-system
description: 统一双向同步系统：mega-sync.sh + GitHub + 身份模板 + 设置模板，Windows和Linux完全同步
metadata: 
  node_type: memory
  type: project
  originSessionId: 2e1b0d48-eec3-4337-bfe6-ca229b1c1936
---

## 统一同步系统 (2026-05-18)

### 架构
- **GitHub 私有仓库**: `sunxiaohu66322/unified-sync`
- **脚本**: `~/dotfiles/unified-sync/mega-sync.sh`
- **命令**: `mega-sync {sync|push|pull|status|identity|apply-settings}`

### 同步范围
- **同步**: Claude Code (skills/hooks/commands/memory/projects/agents/rules/CLAUDE.md/RTK.md) + Hermes (skills/hooks/plugins/memories/phoenix/luban/HERMES.md/USER.md)
- **不同步**: settings.json, config.yaml, IDENTITY.md, SOUL.md, IDENTITY_CLOUD.md, auth, .env, state.db, sessions/

### 模板系统（解决环境差异）
- **身份模板**: `identity/hermes-1.template.md`, `hermes-3.template.md`, `cloud-3.template.md`
  - `{{NODE}}`, `{{NODE_NAME}}`, `{{NODE_ROLE}}`, `{{LUBAN_NAME}}`, `{{CLOUD_ROLE}}`, `{{HERMES_DIR}}`
  - Linux=爱马仕1号/主系统, Windows=爱马仕3号/工具节点
- **设置模板**: `settings/claude-settings.template.json`, `hermes-config.template.yaml`
  - `{{ANTHROPIC_BASE_URL}}`, `{{SMALL_FAST_MODEL}}`, `{{BASH_CMD}}`, `{{HOOK_PREFIX}}` 等
  - node-1.vars (Linux) vs node-3.vars (Windows) 提供变量值
- **渲染命令**: `mega-sync identity` 和 `mega-sync apply-settings`

### 关键差异对照
| 设置项 | Linux (Node 1) | Windows (Node 3) |
|--------|---------------|-----------------|
| ANTHROPIC_BASE_URL | localhost:18721 | 192.168.0.194:18721 |
| SMALL_FAST_MODEL | mimo-v2.5-pro | MiniMax-M2.7-highspeed |
| BASH_CMD | bash | C:/Git/usr/bin/bash.exe |
| HOOK_PREFIX | (空) | C:/Git/usr/bin/bash.exe |
| HERMES_DIR | /home/simon/.hermes | C:\Users\Administrator\.hermes |

### Linux GitHub 认证
- 使用 `x-access-token:gho_xxx@github.com` 格式的 HTTPS URL
- SSH key 未注册到 GitHub（需后续配置）

## Why: 两台机器运行 Hermes + Claude Code，需要技能/钩子/记忆/Phoenix 保持同步，但身份和设置各不相同
## How to apply: 每次修改后运行 `mega-sync sync`；首次部署运行 `mega-sync identity` + `mega-sync apply-settings`