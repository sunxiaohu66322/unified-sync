---
name: claude-dotfiles-sync
description: Claude Code 双向合并同步方案：Git + symlink，Windows 和 107 服务器之间同步记忆、技能、hooks 等
metadata: 
  node_type: memory
  type: project
  originSessionId: 1e954ecd-9bf2-40ef-947b-3811e5f92cb6
---

# Claude Code 双向合并同步

## 架构
- **GitHub 私有仓库**: `sunxiaohu66322/claude-dotfiles`
- **Windows**: `~/.claude` → symlink → `/d/Users/Administrator/dotfiles/claude`（待切换，当前指向 G 盘）
- **107 服务器**: `~/.claude` → symlink → `/home/simon/dotfiles`

## 同步范围
- **同步**: CLAUDE.md, RTK.md, memory/, skills/, hooks/, agents/, commands/, rules/, projects/*/memory/
- **不同步**: settings.json, settings.local.json, mcp.json, config.json, trusted_dirs.json, 日志, 缓存, 会话数据

## 同步命令
```bash
bash ~/dotfiles/claude/claude-sync.sh sync   # 双向同步（推荐）
bash ~/dotfiles/claude/claude-sync.sh push   # 只推送
bash ~/dotfiles/claude/claude-sync.sh pull   # 只拉取
bash ~/dotfiles/claude/claude-sync.sh status # 查看状态
```

## 安全机制
- `--autostash`: 不会丢未提交的改动
- `--rebase`: 保持线性历史
- 冲突时暂停，不自动覆盖
- Git 历史可回溯

## 待完成
- [ ] Windows 上执行 `switch-claude-symlink.sh` 切换 symlink（需在 Claude Code 关闭后）
- [ ] 配置定时自动同步（Windows Task Scheduler + Linux cron）
- [ ] 107 上 `claude-sync.sh` 脚本路径修复（当前脚本里 CLAUDE_DIR 指向 claude/ 子目录，但 107 上 dotfiles/ 根目录就是内容）

## Why: 两台机器各自运行 Claude Code，需要记忆和技能保持同步，且不能覆盖丢失
## How to apply: 每次使用完 Claude Code 后运行 `claude-sync sync`，或配置自动同步