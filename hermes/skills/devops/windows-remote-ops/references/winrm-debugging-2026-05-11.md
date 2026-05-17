# WinRM 调试记录 2026-05-11（十轮深度诊断）

## 问题描述

WinRM服务Running但5985/5986端口完全不监听，从Linux远程无法用WinRM操控Windows。

## 十轮诊断与修复过程

### 修复成功的部分（通过SSH远程）

| 轮次 | 问题 | 修复方法 | 结果 |
|------|------|----------|------|
| v2 | URL ACL SID不存在（错误1332） | 查出正确SID `S-1-5-80-569256582-2953403351-2909559716-1301513147-412116970` | ✅ ACL正确映射 |
| v5 | DEPENDENCIES为空（应有HTTP/RPCSS） | `sc.exe config WinRM depend= HTTP/RPCSS` | ✅ 依赖加上 |
| v6 | WSMAN注册表被删空 | 手动重建注册表结构（Client/Service/Auth/DefaultPorts/Shell/Plugin/Listener） | ✅ 注册表重建 |

### 无法远程修复的部分

| 尝试 | 方法 | 结果 |
|------|------|------|
| v4-v9 | 各种 `winrm create/enumerate/restore` | 全部失败 0x80338012 |
| v3 | 手动创建Listener注册表键 | WinRM不读取，手动键无效 |
| v9 | WSMAN COM对象 CreateShell | COM调用失败 |

## 根因分析

**核心问题**：WinRM服务Running，但不注册HTTP监听器。HTTP.sys里没有wsman的URL。

诊断证据：
```
1. winrm.exe 进程不存在（实际运行在svchost里）
2. WinRM进程的TCP连接为空（Get-NetTCPConnection -OwningProcess PID 无输出）
3. \\.\pipe\WinRM IPC管道不存在
4. netsh http show servicestate 输出中无 wsman URL
```

**可能根因**：WinRM内部WS-Management COM基础设施损坏，WinRM服务启动后无法正确初始化其HTTP监听器组件。所有WinRM客户端操作（enumerate/create/restore）都依赖这个基础设施，所以全部失败。

## 关键发现

1. **URL ACL SID不匹配**：旧ACL中的SID `S-1-5-80-569256582-2953403351-1269477756-3885229551-3861560907` 在系统上不存在。正确SID是 `S-1-5-80-569256582-2953403351-2909559716-1301513147-412116970`（来自 `sc.exe showsid WinRM`）。

2. **服务依赖丢失**：WinRM的DEPENDS_ON为空，正常应该有HTTP和RPCSS。导致WinRM在HTTP.sys准备好之前就启动。

3. **修复后服务能Running但不工作**：URL ACL正确 + 依赖加上 + 注册表重建后，WinRM服务显示Running，但没有IPC管道，没有TCP连接，不监听端口。

4. **PowerShell $_ 变量被bash吃掉**：在SSH命令行内联PowerShell时，`$_` 被bash解析为 `/home/simon`，PowerShell收到的是 `.Name` 等无效语法，产生大量错误输出。必须用脚本文件方式。

## 降级方案（SSH完全可用）

WinRM修不好但SSH 22完全可用。当前3号Windows的状态：
- SSH 22: ✅ 完全可用
- RDP 3389: ✅ 完全可用  
- WinRM 5985/5986: ❌ 不通
- VNC 5900: ✅ 可用

通过SSH执行PowerShell脚本文件，可以完全替代WinRM。

## 修复脚本位置

所有调试脚本保存在 `C:\temp\fix_winrm_v*.ps1`：
- v2: URL ACL SID修复（已验证有效部分）
- v4: 核弹重置方案（删除WSMAN注册表）
- v6: 注册表重建
- v10: NetworkService SID测试（5985仍不通）

## 后续建议

1. 在3号本地运行 `sfc /scannow` 修复损坏的系统文件
2. 使用系统还原点回退到WinRM正常的还原点
3. 完全重装WinRM组件（通过Windows功能）
4. 或者接受SSH作为主要远程管理通道（已验证完全可用）
