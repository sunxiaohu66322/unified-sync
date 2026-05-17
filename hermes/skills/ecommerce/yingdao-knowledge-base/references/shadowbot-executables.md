# ShadowBot 可执行文件参考

## 安装目录: `C:\Program Files\ShadowBot\shadowbot-6.0.30\`

| 文件 | 大小 | 用途 |
|------|------|------|
| ShadowBot.Shell.exe | 545KB | GUI主程序（日常操作界面） |
| ShadowBot.Shell.StandaloneLauncher.exe | 543KB | 独立启动器 |
| ShadowBot.Shell.Console.Plate.KMM.exe | 172KB | 控制台版（用途待确认） |
| ShadowBot.Explorer.exe | 303KB | 内置浏览器 |
| ShadowBot.UIAutomation.Provider.exe | 180KB | UI自动化提供者 |
| ShadowBot.ChromeBridge.exe | — | Chrome浏览器桥接 |
| ShadowBot.Mobile.Provider.exe | 156KB | 移动端自动化 |
| ShadowBot.VirtualDesktop.exe | 275KB | 虚拟桌面 |
| ShadowBot.VirtualDesktopBridge.exe | 172KB | 虚拟桌面桥接 |
| ShadowBot.Shell.LicenseTool.exe | 543KB | 许可证工具 |
| ShadowBot.Shell.MobileDeviceManager.exe | 303KB | 移动设备管理 |
| ShadowBotRDP.exe | 6.4MB | 远程桌面 |
| winvnc.exe | 3MB | VNC服务 |
| ffmpeg.exe | 43MB | 视频处理 |
| 7za.exe | 1.3MB | 压缩工具 |
| CefSharp.BrowserSubprocess.exe | 176KB | CefSharp浏览器子进程 |

## URI协议入口

**关键区分**: `ShadowBot.exe` vs `ShadowBot.Shell.exe`

- `C:\Program Files\ShadowBot\ShadowBot.exe` — URI协议处理程序，接受 `shadowbot:Run?robot-uuid=XXX` 参数
- `C:\Program Files\ShadowBot\shadowbot-6.0.30\ShadowBot.Shell.exe` — GUI主程序

注册表位置: `HKLM:\Software\Classes\shadowbot\Shell\Open\Command`
默认值: `"c:\program files\shadowbot\ShadowBot.exe" %1`

## 进程运行时

| 进程名 | 作用 |
|--------|------|
| ShadowBot.Shell | GUI主进程 |
| ShadowBot.ChromeBridge | Chrome浏览器通信桥 |
| ShadowBot.UIAutomation.Provider | UI自动化 |
| ShadowBot.VirtualDesktopBridge | 虚拟桌面支持 |
| CefSharp.BrowserSubprocess | 内置浏览器渲染 |
