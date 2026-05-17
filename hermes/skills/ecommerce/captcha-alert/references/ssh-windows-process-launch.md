# SSH→Windows 持久化进程启动技术

## 核心问题
从Linux SSH到Windows执行命令时，SSH断开后进程通常会被终止。需要一种方式让进程独立于SSH连接持续运行。

## 方案对比

| 方案 | 结果 | 问题 |
|------|------|------|
| `Start-Process powershell ...` | ❌ 失败 | SSH中引号嵌套地狱，参数解析错误 |
| `& powershell ...` (backgrounding) | ❌ 拒绝 | terminal()拒绝backgrounding语法 |
| `powershell -EncodedCommand ...` | ⚠️ 可运行但 | 编码复杂，且进程可能随SSH断开 |
| `Invoke-WmiMethod Win32_Process::Create` | ✅ 成功 | 进程完全独立，SSH断开不影响 |

## 正确做法：WMI创建进程

```powershell
# launch_xxx.ps1 启动器脚本
param([string]$ShopKey = "未知店铺")

$cmd = 'cmd.exe /c start /min powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Users\Administrator\target_script.ps1" -ShopKey "' + $ShopKey + '"'
$proc = Invoke-WmiMethod -Class Win32_Process -Name Create -ArgumentList $cmd
# ReturnCode=0 成功，ProcessId是cmd.exe的PID（不是最终PowerShell的PID）
```

从Linux调用：
```bash
ssh Administrator@192.168.0.107 'powershell -File C:\Users\Administrator\launch_xxx.ps1 -ShopKey shop_03'
```

## PID文件注意事项
- **必须用绝对路径** `C:\Users\Administrator\xxx_pid.txt`
- **不能用 `$env:TEMP`** — SSH session的TEMP可能解析到D盘（`D:\Users\Administrator\AppData\Local\Temp`），桌面session用的是C盘
- **不能用 `$env:USERPROFILE`** — SSH中可能解析错误

## 引号转义经验
SSH→PowerShell的引号嵌套是最大痛点：
1. 尽量避免在SSH命令行中直接写复杂PowerShell命令
2. 把逻辑写在.ps1脚本文件中，SSH只调用 `powershell -File script.ps1`
3. 需要传参数时，用简单的 `-ParamName value` 格式
4. WMI Create的ArgumentList用单引号包裹整个cmd字符串