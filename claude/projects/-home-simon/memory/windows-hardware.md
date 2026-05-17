---
name: Windows主机硬件配置
description: 192.168.0.107 主机硬件配置和系统建议
type: project
originSessionId: 59af360a-1116-4fd1-9ce4-5efc0088930d
---
# Windows 主机硬件配置 (192.168.0.107)

## 硬件
- CPU: 双路 Intel Xeon E5-2667 v3 @ 3.20GHz (8核16线程 x2 = 16核32线程)
- 内存: 64GB DDR4 (4x16GB)
- 显卡: NVIDIA RTX 2060 4GB
- 系统: Windows 10 21H2 (19044.7184)

## 系统建议
- 当前 Win10 21H2 于2025年6月停止支持，建议更换
- E5 v3 无 TPM2.0，装 Win11 需绕限制
- **推荐: Win10 LTSC 2021** — 精简稳定，支持到2032年，100%兼容现有软件
- SSH 服务待安装（需退出安全模式后执行 dism 命令）

## 远程连接
- SSH: 待开启（端口22，密钥 ~/.ssh/id_ed25519_simon，用户 Administrator）
- SMB 139端口通，445不通
- 向日葵/AweSun 可用

**Why:** 主机需要重装或修复，记录硬件配置用于系统选型
**How to apply:** 重装系统时选 Win10 LTSC 2021，SSH 开启后可远程操作