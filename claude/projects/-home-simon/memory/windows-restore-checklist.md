---
name: Windows主机重装恢复清单
description: 192.168.0.107 Windows 10 主机重装系统后的软件安装和配置恢复清单
type: project
originSessionId: 59af360a-1116-4fd1-9ce4-5efc0088930d
---
# Windows 主机重装恢复清单 (192.168.0.107)

**系统**: Windows 10 (19044.7184)
**用户**: Administrator
**盘符规划**: C=系统, D/E/G=数据/程序, J=备份目标

---

## 一、必装软件（按优先级排序）

### 开发工具
1. **Git** - `C:\Git` (Git-2.53.0-64-bit.exe 已在桌面)
2. **Python 3.14** - `C:\Python314` (最新版，替代3.10/3.11/3.12)
3. **Python 3.11** - `C:\Python311` (兼容性保留)
4. **Node.js** - `C:\Program Files\nodejs` (v25.2.1)
5. **GitHub CLI** - `D:\Program Files\GitHub CLI` (v2.87.3)
6. **PHP** - `C:\tools\php85`
7. **MySQL** - `C:\tools\mysql\current\bin`
8. **Ollama** - `D:\Users\Administrator\AppData\Local\Programs\Ollama`
9. **Visual Studio 2019 Community** - 含 .NET 8 SDK, Windows SDK 10.1.19041

### AI/效率工具
10. **Claude Code** - 桌面有启动脚本 Claude Code.bat / Claude Code (WT).bat
11. **CodePilot** - CodePilot.Setup.0.48.1.exe 已在桌面
12. **MiniMax** - `E:\Program Files\MiniMax\MiniMax.exe`
13. **StepFun/阶跃星辰** - `E:\Program Files (x86)\juai\StepFun\StepFun.exe`
14. **ShadowBot** - `c:\program files\shadowbot\ShadowBot.exe`

### 网络/代理
15. **Clash Verge** - `C:\Program Files\Clash Verge`
16. **Proxifier PE** - 启动项有

### 远程控制
17. **向日葵/AweSun** - `e:\Program Files\Oray\AweSun\AweSun.exe`
18. **RealVNC Viewer** - v7.15.1
19. **SunloginClient** - 向日葵

### 浏览器
20. **Google Chrome** - v147

### 文件/文档
21. **OneCommander** - `C:\Program Files\OneCommander` (v3.108.0, 文件管理器)
22. **Foxit PDF Editor** - v14.0.2
23. **WinRAR** - 桌面有 winrar 目录
24. **Kutools for Excel**
25. **MarkText** - 桌面有安装包

### 通讯
26. **微信** - `E:\Program Files (x86)\Weixin\Weixin.exe`
27. **腾讯会议** - 桌面有 TencentMeeting

### 输入/辅助
28. **Quicker** - `C:\Program Files\Quicker` (v1.44.55, 效率启动器)
29. **Ditto** - `C:\Program Files\Ditto\Ditto.exe` (剪贴板)
30. **TickTick** - 滴答清单
31. **MicLink/AiMouse** - `C:\MicLink\AiMouse.exe` (鼠标辅助)
32. **闪电说** - `D:\Program Files (x86)\Shandianshuo`

### 游戏/娱乐
33. **Steam** - `g:\Program Files (x86)\Steam`
34. **WeGame** - `D:\Program Files (x86)\WeGame`
35. **reWASD** - `E:\Program Files\reWASD` (手柄映射)
36. **Overwolf** - `E:\Program Files (x86)\overwolf`

### 系统/工具
37. **WSL** - Windows Subsystem for Linux v2.6.3
38. **chfsgui** - `D:\chfsgui\release\chfsgui.exe` (局域网共享)
39. **EasyClaw/OpenClaw** - `D:\Program Files (x86)\easyclaw`
40. **Bandicam** - 录屏
41. **Bulk Rename Utility** - 批量重命名
42. **Navicat** - 数据库管理
43. **NoSQLBooster** - MongoDB管理
44. **DiskInternals Research**
45. **Microsoft Access database engine 2010**

### VC++ 运行时（游戏和软件依赖）
- VC++ 2005/2008/2010/2012/2013 Redistributable
- VC++ 2019 Debug Runtime
- VC++ 2022 Minimum + Additional Runtime (14.44)

---

## 二、环境变量 PATH

### 系统 PATH
```
C:\Python311\Scripts\;C:\Python311\;C:\Python314\Scripts\;C:\Python314\;C:\Program Files\ShadowBot;D:\Python310\Scripts\;D:\Python310\;C:\WINDOWS\system32;C:\WINDOWS;C:\WINDOWS\System32\Wbem;C:\WINDOWS\System32\WindowsPowerShell\v1.0\;C:\WINDOWS\System32\OpenSSH\;C:\Program;C:\Program\Scripts;C:\ProgramData\chocolatey\bin;D:\Program Files (x86)\pcsuite\;C:\Program Files\dotnet\;D:\Program Files\GitHub CLI\;C:\Program Files\nodejs\;C:\tools\php85;C:\Git\cmd
```

### 用户 PATH
```
D:\Users\Administrator\.cargo\bin;D:\Users\Administrator\HermesRPG\hermes-windows;C:\Git\mingw64\bin;C:\Git\usr\local\bin;C:\Git\usr\bin;C:\Python311\Scripts;C:\Python311;C:\Python314\Scripts;C:\Python314;C:\Program Files\ShadowBot;D:\Python310\Scripts;D:\Python310;C:\WINDOWS\system32;C:\WINDOWS;C:\WINDOWS\System32\Wbem;C:\WINDOWS\System32\WindowsPowerShell\v1.0;C:\WINDOWS\System32\OpenSSH;C:\Program;C:\Program\Scripts;C:\ProgramData\chocolatey\bin;D:\Program Files (x86)\pcsuite;C:\Program Files\dotnet;C:\Git\cmd;D:\Program Files\GitHub CLI;C:\Program Files\nodejs;D:\Users\Administrator\HermesRPG\hermes-windows;D:\Users\Administrator\AppData\Roaming\npm;D:\Users\Administrator\AppData\Local\npm;C:\Users\Administrator\.npm-global\bin;C:\Users\Administrator\.local\bin;G:\Users\Administrator\.claude\bin;G:\Users\Administrator\.bun\bin;C:\Users\Administrator\.nvm\current\bin;C:\Git\usr\bin\vendor_perl;C:\Git\usr\bin\core_perl;C:\tools\mysql\current\bin;C:\tools\php85;D:\Users\Administrator\AppData\Local\Programs\Ollama;E:\NodePackages
```

---

## 三、开机启动项

| 软件 | 路径 |
|------|------|
| Clash Verge | `C:\Program Files\Clash Verge\clash-verge.exe` |
| Proxifier PE | 启动项快捷方式 |
| CodePilot | CodePilot-AutoStart.vbs |
| TickTick | 启动项快捷方式 |
| Ditto | `C:\Program Files\Ditto\Ditto.exe` |
| 微信 | `E:\Program Files (x86)\Weixin\Weixin.exe -autorun` |
| OneCommander | `C:\Program Files\OneCommander\OneCommander.exe -nowindow` |
| StepFun | `E:\Program Files (x86)\juai\StepFun\StepFun.exe` |
| ShadowBot | `c:\program files\shadowbot\ShadowBot.exe --autorun` |
| MiniMax | `E:\Program Files\MiniMax\MiniMax.exe` |
| EasyClaw | `D:\Program Files (x86)\easyclaw\easyclaw.exe` |
| MicLink/AiMouse | `C:\MicLink\AiMouse.exe -auto` |
| Quicker | `C:\Program Files\Quicker\Quicker.exe -autorun` |
| Steam | `g:\Program Files (x86)\Steam\steam.exe -silent` |
| WeGame | `D:\Program Files (x86)\WeGame\client_launcher.exe -auto_start` |
| reWASD Engine | `E:\Program Files\reWASD\reWASDEngine.exe` |
| Overwolf | `E:\Program Files (x86)\overwolf\OverwolfLauncher.exe -overwolfsilent` |
| chfsgui | `D:\chfsgui\release\chfsgui.exe /auto` |
| 闪电说 | `D:\Program Files (x86)\Shandianshuo\shandianshuo.exe --autostart` |
| AweSun/向日葵 | `e:\Program Files\Oray\AweSun\AweSun.exe --cmd=autorun` |

---

## 四、需要备份到 J 盘的数据

### 用户数据（优先级高）
- `C:\Users\Administrator\Desktop` - 桌面（大量脚本、文档、项目）
- `C:\Users\Administrator\Documents` - 文档
- `C:\Users\Administrator\.claude` - Claude Code 配置
- `C:\Users\Administrator\.npm-global` - npm 全局包
- `C:\Users\Administrator\.nvm` - nvm 配置
- `C:\Users\Administrator\.cargo` - Rust cargo
- `C:\Users\Administrator\.local` - 本地工具
- `C:\Users\Administrator\AppData\Roaming` - 各软件配置（按需）
- `C:\Users\Administrator\WindowsPowerShell` - PS 配置

### 应用配置
- Clash Verge 配置/规则
- Proxifier 规则
- Quicker 配置
- ShadowBot 配置
- OneCommander 配置
- Ditto 剪贴板历史
- reWASD 手柄配置
- chfsgui 共享配置

### 注册表
- 系统 PATH 和用户 PATH（已记录上方）
- 开机启动项（已记录上方）

---

## 五、重装后快速恢复步骤

1. 装完系统先开 SSH，连上后远程操作
2. 装浏览器 Chrome
3. 装 Clash Verge + Proxifier，恢复网络
4. 装 Git，恢复代码环境
5. 装 Python 3.14 + 3.11
6. 装 Node.js
7. 装 VC++ 运行时合集
8. 恢复环境变量 PATH
9. 按需装其他软件
10. 恢复启动项
11. 从 J 盘恢复用户数据

**Why:** 主机需要重装系统，需要完整记录当前软件和配置以便快速恢复
**How to apply:** 重装系统后按此清单逐步恢复，优先网络和开发环境