---
name: wine-windows-apps
version: 0.1.0
description: 在1号Linux上通过Wine运行Windows GUI应用——.NET/CefSharp程序部署、真实X桌面vs Xvfb选择、winetricks依赖安装、systemd守护配置
triggers:
  - Wine
  - Windows程序
  - .NET
  - CefSharp
  - winetricks
  - wineboot
  - winecfg
  - Windows移植
  - exe
---

# Wine Windows 应用部署

在1号Linux节点上通过Wine运行Windows GUI应用的标准化流程。特别针对 .NET + CefSharp（内嵌Chromium）类应用。

## 核心决策：Xvfb vs 真实X桌面

**这是最关键的决策点，直接决定成败。**

| 场景 | 推荐方案 | 原因 |
|------|---------|------|
| 无GUI的CLI/服务端程序 | Xvfb 或 无DISPLAY | 不需要渲染 |
| 简单WinForms/WPF | Xvfb 可能够 | 基础渲染需求低 |
| **CefSharp/Chromium内嵌** | **必须真实X桌面** | CefSharp需要真实GPU渲染管线，Xvfb是假帧缓冲会导致崩溃。已验证：DyServer.exe(CefSharp 109)在DISPLAY=:1下稳定运行 |
| 任何需要OpenGL/DirectX的 | 真实X桌面 或 QEMU VM | Xvfb不支持硬件加速 |

**1号Linux当前环境**：
- XFCE4桌面在VNC `:1` 上运行（X.Org 21.1.11）
- `DISPLAY=:1` 可用于Wine进程
- VNC密码：123456
- websockify端口6080（仅网页noVNC用，VNC客户端直连5901）

## 标准部署流程

### 1. 初始化Wine Prefix

```bash
export WINEPREFIX=/home/simon/.wine
export DISPLAY=:1

# 初始化（64位prefix）
wineboot --init

# 验证
ls $WINEPREFIX/drive_c/
```

### 2. 安装依赖

```bash
# .NET Framework（常见需求）
# dotnet45 → dotnet46 → dotnet461 逐步升级
DISPLAY=:1 WINEPREFIX=~/.wine winetricks -q dotnet461
# 耗时约20-30分钟，.NET 4.6.1最终版本: 4.6.01055

# 验证.NET版本
wine reg query "HKLM\\SOFTWARE\\Microsoft\\NET Framework Setup\\NDP\\v4\\Full" /v Version

# 其他常见依赖
# winetricks corefonts      # 中文字体
# winetricks vcrun2019      # VC++ Runtime
# winetricks dxvk           # DirectX→Vulkan翻译层
```

**⚠️ winetricks 必须设 DISPLAY**：winetricks安装.NET时会弹出GUI窗口，没有DISPLAY会卡住。用 `DISPLAY=:1`。

### 3. 部署应用文件

```bash
# 创建应用目录
mkdir -p /mnt/hdd/<AppName>

# 从3号Windows拷贝（SSH方式）
scp -r Administrator@192.168.0.107:"<Windows路径>/*" /mnt/hdd/<AppName>/

# 注意中文文件名：rsync/scp可能因编码问题失败
# 如果遇到编码问题，在Windows端先打成zip再传
```

### 4. 测试运行

```bash
export DISPLAY=:1
export WINEPREFIX=/home/simon/.wine

# 前台测试（观察输出）
wine /mnt/hdd/<AppName>/<App>.exe

# 减少Wine噪音日志
WINEDEBUG=fixme-all wine /mnt/hdd/<AppName>/<App>.exe

# 后台运行测试
wine /mnt/hdd/<AppName>/<App>.exe &
```

### 5. 安装中文字体（关键！）

Wine 默认没有中文字体，所有中文显示为方块□。**`winetricks fakechinese` 不可靠**（实测无效），必须手动安装 Windows 原生字体。

```bash
WINE_FONT_DIR=~/.wine/drive_c/windows/Fonts

# 方法1：从3号Windows拷贝（推荐，最完整）
# 先在Windows端把字体拷到可访问的盘
ssh Administrator@192.168.0.107 "powershell -Command \"Copy-Item 'C:\Windows\Fonts\msyh*' 'J:\tmp-fonts\'\""
scp Administrator@192.168.0.107:"J:\\tmp-fonts\\*" $WINE_FONT_DIR/

# 必须拷贝的字体：
# msyh.ttc    — 微软雅黑（最常用，CefSharp/WPF默认字体）
# msyhbd.ttc  — 微软雅黑粗体
# simsun.ttc  — 宋体
# simhei.ttf  — 黑体
# simfang.ttf — 仿宋

# 方法2：如果无法从Windows获取，用Linux系统字体（效果不如原生）
cp /usr/share/fonts/truetype/wqy/wqy-microhei.ttc $WINE_FONT_DIR/
```

**字体注册表替换**（让Windows程序找"微软雅黑"时映射到实际字体）：

```bash
cat > /tmp/font_sub.reg << 'EOF'
[HKEY_LOCAL_MACHINE\Software\Microsoft\Windows NT\CurrentVersion\FontSubstitutes]
"MS Shell Dlg"="Microsoft YaHei"
"MS Shell Dlg 2"="Microsoft YaHei"
EOF
DISPLAY=:1 WINEPREFIX=~/.wine wine regedit /tmp/font_sub.reg
```

**⚠️ 安装字体后必须重启Wine应用才能生效。**

### 6. 配置systemd守护

```ini
# /etc/systemd/system/<appname>.service
[Unit]
Description=<AppName> via Wine
After=display-manager.service

[Service]
Type=simple
User=simon
Environment=DISPLAY=:1
Environment=WINEPREFIX=/home/simon/.wine
Environment=WINEDEBUG=fixme-all,warn-all
WorkingDirectory=/mnt/hdd/<AppName>
ExecStart=/mnt/hdd/<AppName>/run-<appname>.sh
Restart=on-failure
RestartSec=10
KillMode=control-group
KillSignal=SIGTERM
TimeoutStopSec=30
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

**⚠️ `After=` 不能用 `graphical.target`**（1号Linux无此target，会报 `Unit graphical-session.target not found`），用 `After=display-manager.service`。

**⚠️ stdin必须重定向**：CefSharp类程序必须 `exec wine App.exe </dev/null`，否则systemd环境下stdin行为异常导致崩溃。**不要用日志重定向** `>> log 2>&1`，同样会改变stdout行为导致崩溃。需要日志时用 `WINEDEBUG` 环境变量 + `StandardOutput=journal`。

**完整启动脚本示例**（`/mnt/hdd/<AppName>/run-<appname>.sh`）：
```bash
#!/bin/bash
export DISPLAY=:1
export WINEPREFIX=/home/simon/.wine
cd /mnt/hdd/<AppName>
export WINEDEBUG=fixme-all,warn-all
exec wine <App>.exe </dev/null
```
systemd ExecStart 指向此脚本即可。

## 陷阱与踩坑

### 1. Xvfb下CefSharp崩溃
**症状**：手动运行OK但几分钟后退出，或watchdog下5秒崩溃循环（exit code 1）。
**根因**：Xvfb是虚拟帧缓冲，CefSharp的Chromium渲染引擎需要真实X服务器的渲染管线。
**修复**：改用真实X桌面（`DISPLAY=:1`），1号Linux已有XFCE4+VNC。

### 2. watchdog日志重定向导致崩溃
**症状**：`wine App.exe >> log 2>&1` 启动后立即崩溃，去掉重定向就正常。
**根因**：管道重定向改变了stdin/stdout行为，CefSharp检测到没有真实tty后崩溃。
**修复**：不用重定向。启动脚本中用 `exec wine App.exe </dev/null` 显式重定向stdin。需要日志时用 `WINEDEBUG=fixme-all,warn-all` + systemd journal。

### 3. winetricks下载SSL失败
**症状**：winetricks下载.NET安装包时SSL证书验证失败。
**修复**：手动预下载安装包到 `~/.cache/winetricks/dotnet461/`，然后重新运行winetricks。

### 4. ntlm_auth警告
**症状**：`ntlm_auth was not found`，`no NTLM support`。
**影响**：非致命，除非应用需要Windows域认证。忽略即可。

### 5. ALSA声卡警告
**症状**：`Unknown PCM default`，`No devices found in registry`。
**影响**：非致命，headless服务器没有声卡正常。忽略。

### 6. 中文文件名编码问题
**症状**：rsync/scp从Windows拷贝含中文文件名的目录时部分文件丢失。
**修复**：在Windows端用PowerShell `Compress-Archive` 打包成zip再传，或在Linux端用 `convmv` 转码。

### 7. 中文字体显示为方块□
**症状**：Wine应用中所有中文显示为方块，但Linux终端中文正常。
**根因**：Wine环境没有Windows中文字体，且`winetricks fakechinese`不可靠（实测无效）。
**修复**：从Windows拷贝原生字体（msyh.ttc/simsun.ttc等）到 `~/.wine/drive_c/windows/Fonts/`，并注册字体替换表。详见步骤5。

### 8. Wine prefix被清空后需重建
**症状**：`~/.wine/` 目录为空或不存在。
**修复**：重新 `wineboot --init` + `winetricks dotnet461`，完整流程约30分钟。

### 9. Thunar文件管理器看不到/mnt/下的磁盘
**症状**：VNC桌面打开Thunar，侧边栏没有机械硬盘等磁盘，点击"计算机"里的盘也打不开。
**根因**：fstab静态挂载到/mnt/的磁盘不由udisks2管理，Thunar侧边栏只显示udisks2管理的设备。
**修复**：添加GTK3书签，在Thunar侧边栏创建快捷入口：
```bash
cat > ~/.config/gtk-3.0/bookmarks << 'EOF'
file:///mnt/hdd 机械硬盘
file:///mnt/hdd/<AppName> <AppName>
EOF
```

### 10. 创建XFCE4桌面快捷方式
```bash
cat > ~/Desktop/<AppName>.desktop << 'EOF'
[Desktop Entry]
Name=<应用名>
Comment=<描述>
Exec=env DISPLAY=:1 WINEPREFIX=/home/simon/.wine wine /mnt/hdd/<AppName>/<App>.exe
Icon=wine
Terminal=false
Type=Application
Categories=Network;
StartupNotify=true
EOF
chmod +x ~/Desktop/<AppName>.desktop
# 刷新桌面
DISPLAY=:1 xfdesktop --reload
```

### 11. 从Windows拷贝字体更可靠的方法
直接scp Windows路径（如 `C:\Windows\Fonts\`）会因路径转义问题失败。可靠方法：
```bash
# 1. 在Windows端用PowerShell拷到临时目录
ssh Administrator@192.168.0.107 "powershell -Command \"Copy-Item 'C:\Windows\Fonts\msyh*' 'J:\tmp-fonts\' -Force\""
# 2. scp从临时目录拉过来
scp Administrator@192.168.0.107:"J:\\tmp-fonts\\*" ~/.wine/drive_c/windows/Fonts/
# 3. 清理Windows端临时文件
ssh Administrator@192.168.0.107 "powershell -Command \"Remove-Item 'J:\tmp-fonts\' -Recurse -Force\""
```

## 常用命令

```bash
# 查看Wine版本
wine --version

# 查看Wine配置（GUI）
DISPLAY=:1 winecfg

# 查看已安装的.NET版本
wine reg query "HKLM\\SOFTWARE\\Microsoft\\NET Framework Setup\\NDP\\v4\\Full" /v Version

# 终止所有Wine进程
wineserver -k

# 清理Wine prefix（慎用！会删除所有已装程序）
rm -rf ~/.wine

# 查看Wine进程
ps aux | grep -E 'wine|\.exe' | grep -v grep
```

## 与QEMU VM方案的对比

当Wine方案失败时的备选路线，见 `qemu-vm` skill。

| 维度 | Wine + 真实桌面 | QEMU/KVM VM |
|------|---------------|-------------|
| 部署时间 | 30分钟 | 2-4小时（装系统） |
| 内存占用 | ~800MB | ~2GB+ |
| 兼容性 | .NET OK，CefSharp已验证通过 | 100% |
| 维护成本 | 中 | 高 |
| 崩溃风险 | 有 | 低 |

## 文件索引

- `references/dotnet-install.md` — .NET Framework在Wine中的安装细节与踩坑
- `templates/wine-app.service` — systemd服务模板（替换<APPNAME>即可使用）
- `templates/run-wine-app.sh` — Wine应用启动脚本模板（含stdin重定向防CefSharp崩溃）
