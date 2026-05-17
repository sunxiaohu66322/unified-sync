---
name: hermes-sync-setup
description: Hermes Agent 双向同步方案：Git + cp-based sync，Windows 和 Linux 之间同步 skills/hooks/plugins/memories/phoenix
metadata:
  type: project
  originSessionId: 2e1b0d48
---

## 架构
- **GitHub 私有仓库**: `sunxiaohu66322/hermes-dotfiles`
- **Windows**: `~/dotfiles/hermes` → 收集/分发 → `C:\Users\Administrator\.hermes\`
- **Linux**: `~/dotfiles/hermes` → 收集/分发 → `/home/simon/.hermes/`

## 同步范围
- **同步**: skills/, hooks/, plugins/, memories/, phoenix/, HERMES.md, USER.md, IDENTITY.md, IDENTITY_CLOUD.md
- **不同步**: config.yaml, auth.json, state.db, sessions/, logs/, SOUL.md, CLAUDE.md (身份文件), .env, cache/, browser_recordings/, checkpoints/, *.sqlite, *.lock

## 同步命令
```bash
bash ~/dotfiles/hermes/hermes-sync.sh sync   # 双向同步（推荐）
bash ~/dotfiles/hermes/hermes-sync.sh push   # 只推送
bash ~/dotfiles/hermes/hermes-sync.sh pull   # 只拉取
bash ~/dotfiles/hermes/hermes-sync.sh status # 查看状态
```

## 技术细节
- 使用 cp-based sync_dir 替代 rsync（Windows Git Bash 兼容性）
- 跨平台路径检测：支持 HERMES_HOME 环境变量、HOME/.hermes、C:/D: 盘扫描
- skills 分发时不删除目标端独有的技能（只添加/更新）
- phoenix 分发时排除 config.json 和 data/（本机特定配置）

## 待完成
- [ ] Linux 端 GitHub 认证配置（HTTPS credential 或 SSH key）
- [ ] 配置定时自动同步（Windows Task Scheduler + Linux cron）

## Why: 两台机器各自运行 Hermes Agent，需要技能/钩子/插件/记忆/Phoenix 保持同步
## How to apply: 每次使用完 Hermes 后运行 `hermes-sync sync`