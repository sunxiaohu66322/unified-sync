---
name: YZ Drive SMB Fix
description: Y/Z/I盘网络驱动器映射：根因是bash→PowerShell反斜杠转义导致UNC路径失效，不是SMB本身问题
type: project
originSessionId: ff2f2d01-7c25-410e-b338-f70d0f746dbe
---
## Y/Z/I 盘 SMB 网络驱动器映射

**日期**: 2026-05-06

### 问题
- Y盘(\\192.168.0.194\knowledge)、Z盘(\\192.168.0.194\Simon_500G)、I盘(\\192.168.0.194\incoming)无法映射
- Windows报错67(找不到网络名)
- TCP 445端口可达，但tcpdump显示0个SMB包从Windows发出

### 根因
- **bash→PowerShell的反斜杠转义问题**：bash中`\\`变成`\`，导致UNC路径`\\192.168.0.194\knowledge`变成`\192.168.0.194\knowledge`（单反斜杠），Windows不识别为UNC路径
- .NET的`Directory.GetFiles("\\\\192.168.0.194\\knowledge")`可以正常工作，证明SMB客户端本身没问题
- **Why**: bash shell的转义规则与Windows UNC路径格式冲突
- **How to apply**: 在bash中调用PowerShell的`net use`命令时，必须用**单引号**包裹UNC路径：`powershell -Command 'net use Y: "\\192.168.0.194\knowledge" "simon123" /user:simon /persistent:yes'`

### 修复步骤
1. 用单引号包裹PowerShell命令，避免bash转义：`powershell -Command 'net use Y: "\\192.168.0.194\knowledge" "simon123" /user:simon /persistent:yes'`
2. Samba服务器端设置 `server signing = mandatory`（匹配Windows RequireSecuritySignature=True）
3. 映射设为persistent，重启后自动恢复

### 映射结果
| 驱动器 | 远程路径 | 用途 |
|--------|----------|------|
| Y: | \\192.168.0.194\knowledge | 知识库(1TB HDD) |
| Z: | \\192.168.0.194\Simon_500G | 500G盘(court_storage) |
| I: | \\192.168.0.194\incoming | 下载暂存(1TB HDD) |

### 注意
- Samba密码: simon/simon123
- Windows RequireSecuritySignature=True → Samba必须设server signing=mandatory
- I盘写入测试通过(写入/读取/删除)
- 下载软件(qBittorrent等)默认路径设为I:，文件自动出现在服务器/mnt/hdd/incoming

### Jellyfin状态
- Docker容器运行正常，端口8096
- http://192.168.0.194:8096 可访问(HTTP 200)
- 需要浏览器完成初始配置：创建管理员、添加媒体库、配置VAAPI硬件转码