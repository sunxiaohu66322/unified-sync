# DyServer.exe (抖店客服自动回复系统SP) Linux可行性评估

## 项目信息
- **路径**: J:\抖店客服自动回复系统SP (1)\
- **功能**: 抖店客服自动回复，多店铺群控（拼多点群控）
- **店铺数**: 13个目录(0, 66-77)，对应12个抖店
- **数据**: SQLite (sdb.db)，自动备份机制(bak/目录)
- **账号**: setting.ini → UserName=sun66322, ISP=11133

## 技术栈
| 组件 | 技术 | Linux兼容性 |
|------|------|-------------|
| DyServer.exe (1MB) | .NET Framework 4.6.1 + WinForms GUI | ❌ 不可 |
| CefSharp | Chromium Embedded Framework | ❌ Windows专用 |
| SunnyUI.dll | WinForms UI框架 | ❌ Windows专用 |
| SQLite.Interop.dll | Windows原生SQLite | ❌ 需替换 |
| libcef.dll (143MB) | Chromium引擎 | ❌ Windows专用 |
| dyStart.exe (149KB) | 原生Win32 GUI启动器 | ❌ 不可 |
| Newtonsoft.Json / Dapper / ICSharpCode.SharpZipLib | 纯.NET库 | ✅ 可跨平台 |

## 评估结论
**不可在Linux上原生运行**。三个致命障碍：
1. .NET Framework 4.6.1 ≠ .NET Core，无跨平台支持
2. CefSharp是Windows专用Chromium嵌入方案
3. SunnyUI是纯WinForms UI库

## Wine实测结果 ❌ 失败

在1号Linux上完成了完整的Wine部署和测试：

### 环境
- Wine 9.0 + .NET Framework 4.6.01055 (winetricks安装成功)
- Xvfb :99 虚拟显示
- Wine prefix: /mnt/hdd/wine-dyserver

### 结果
- DyServer.exe启动后**5秒内崩溃**，exit code 1
- watchdog脚本自动重启，但每次都崩溃，形成死循环
- CefSharp子进程(gpu-process, network-service, renderer)能短暂启动，但主进程已死

### 崩溃日志关键错误
```
CoGetContextToken apartment not initialised
RoGetActivationFactory Failed to find library for "Windows.Foundation.Diagnostics.AsyncCausalityTracer"
ntlm_auth was not found (NTLM support missing)
ALSA: No devices found / Unknown PCM default
```

### 误判警告
首次手动运行时看到CefSharp子进程启动，误以为程序正常运行了3分钟。**实际上主进程早已崩溃**，只是子进程还在后台存活。判断Wine程序是否真正运行必须：
1. `pgrep -af "DyServer"` 确认主进程存在
2. 检查wine命令的exit code
3. 不能只看子进程列表

## 推荐方案
1. **留在3号Windows做常驻**（最稳定）— NSSM注册服务+开机自启+崩溃重启
2. **Linux QEMU/KVM轻量Windows VM**（2-4GB RAM）
3. ~~Wine~~ — 已实测确认不可行

## 依赖清单（完整）
- .NET Framework 4.6.1 运行时
- VC++ 2015 x86+x64 运行时
- VC++ 2013 x86+x64 运行时
- CefSharp (Chromium浏览器内核)
- System.Data.SQLite + SQLite.Interop.dll
- Newtonsoft.Json, Dapper, Dapper.Contrib
- ICSharpCode.SharpZipLib
- QRCoder
- SunnyUI (WinForms)
- HttpHelper.dll
