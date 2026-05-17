---
name: project_environment
description: SimonApp项目环境路径与基础设施
type: reference
---

# Project Environment

## 目录结构

### 记忆库主目录
`D:\SimonApp\memory`

```
memory/
├── .sync_state.json
├── Archived/
├── daily/
├── logs/
├── openclaw_agents/
├── rules.md
├── sync_memories.py
└── user.md
```

### 大龙虾RPA
`D:\SimonApp\desktop\kiro_auto_clicker`

---

## 项目清单

### Linux 服务器 (192.168.0.194)
- **CodePilot 前端项目**: `/home/simon/SimonApp/codepilot-frontend` (v0.47.0)
- **OpenClaw 版本**: 2026.4.5 (本地模块) / 2026.4.8 (运行中)
- **服务端口**: 3001
- **服务管理**: systemctl --user (openclaw-gateway, codepilot-frontend)
- **冲突脚本**: `/home/simon/SimonApp/restart_codepilot.sh` (已禁用，备份为 .bak)

### Windows E 盘
- **CodePilot 开源项目**: `op7418/CodePilot`
- **Corda Plot 开源项目**
- **部署方式**: Web端（非桌面端）

### Windows 映射盘
- **Y: 盘** → 对应 Linux 服务器 `/server` 文件系统，用于文件传输

---

## 服务状态
- ✅ Gateway (18789): 正常运行
- ✅ CodePilot (3001): 正常运行 (connected: true)
- ⚠️ restart_codepilot.sh 已禁用，不再使用
