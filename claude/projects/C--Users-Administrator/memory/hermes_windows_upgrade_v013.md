---
name: hermes-windows-upgrade-v0.13
description: Windows端Hermes Agent从v0.12.0升级到v0.13.0，Phoenix从V4.8升级到V5.1.1
metadata:
  type: project
  originSessionId: 2e1b0d48
---

## 升级记录 (2026-05-17)

### Hermes Agent
- **v0.12.0 → v0.13.0**: 从Linux(192.168.0.194)拷贝源码，排除venv/.git/__pycache__
- 源码位置: `D:\Users\Administrator\HermesRPG\hermes-windows\`
- venv重建: Python 3.11 + pip install -e .
- hermes.bat 已更新为使用venv的python
- 旧版备份: `D:\Users\Administrator\HermesRPG\hermes-windows-v0.12.0-backup\`

### Phoenix
- **V4.8 → V5.1.1**: 从Linux拷贝完整phoenix目录
- 旧版备份: `C:\Users\Administrator\.hermes\phoenix-v4.8-backup\`
- Phoenix config.json 和 data/ 是本机特定的，不同步

### 仍需手动修复
- [ ] `redact_secrets: false` → 应改为 true（安全隐患）
- [ ] 辅助模型 MiniMax-M2.7 → 考虑换为 mimo-v2.5-pro
- [ ] tirith 安全模块在 Windows 上不支持（平台限制）

## Why: Windows端版本落后导致功能缺失（memory技能包缺失、安全配置低、模型质量差）
## How to apply: 后续升级时同样从Linux拷贝源码+重建venv