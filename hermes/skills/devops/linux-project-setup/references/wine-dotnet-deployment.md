# Wine + .NET Framework 部署参考

基于 DyServer.exe（抖店客服自动回复系统）的实际部署经验整理。

## 环境信息
- **Linux**: Ubuntu 24.04, i5-4590 4核, 16GB RAM
- **Wine**: 9.0 (Ubuntu 9.0~repack-4build3)
- **Wine Prefix**: /mnt/hdd/wine-dyserver（机械硬盘）
- **项目文件**: /mnt/hdd/DyServer/

## 完整部署步骤

### 1. 安装Wine + Xvfb

```bash
sudo dpkg --add-architecture i386
sudo apt-get update
sudo apt-get install -y wine wine64 wine32 xvfb winetricks
```

### 2. 初始化Wine Prefix

```bash
mkdir -p /mnt/hdd/wine-{name}
WINEPREFIX=/mnt/hdd/wine-{name} wine wineboot --init
```

注意：首次初始化会报X server错误，这是正常的（还没启动Xvfb）。

### 3. 启动Xvfb（无头显示）

```bash
Xvfb :99 -screen 0 1024x768x24 &
# 验证
xdpyinfo -display :99 | head -2
```

Xvfb必须持续运行，Wine GUI程序依赖它。建议写进systemd service。

### 4. 安装.NET Framework

**关键：winetricks下载经常失败，必须预缓存文件！**

#### 4a. 修复wget SSL问题

```bash
echo "check_certificate = off" >> ~/.wgetrc
```

#### 4b. 预下载.NET安装包（绕过代理和SSL问题）

```bash
# .NET 4.0
mkdir -p ~/.cache/winetricks/dotnet40
cd ~/.cache/winetricks/dotnet40
wget --no-proxy --no-check-certificate -O dotNetFx40_Full_x86_x64.exe \
  "https://download.microsoft.com/download/9/5/A/95A9616B-7A37-4AF6-BC36-D6EA96C8DAAE/dotNetFx40_Full_x86_x64.exe"

# .NET 4.5
mkdir -p ~/.cache/winetricks/dotnet45
cd ~/.cache/winetricks/dotnet45
wget --no-proxy --no-check-certificate -O dotnetfx45_full_x86_x64.exe \
  "https://download.microsoft.com/download/b/a/4/ba4a7e71-2906-4b2d-a0e1-80cf16844f5f/dotnetfx45_full_x86_x64.exe"

# .NET 4.6
mkdir -p ~/.cache/winetricks/dotnet46
cd ~/.cache/winetricks/dotnet46
wget --no-proxy --no-check-certificate -O NDP46-KB3045557-x86-x64-AllOS-ENU.exe \
  "https://download.microsoft.com/download/6/F/9/6F9673B1-87D1-46C4-BF04-95F24C3EB9DA/enu_netfx/NDP46-KB3045557-x86-x64-AllOS-ENU_exe/NDP46-KB3045557-x86-x64-AllOS-ENU.exe"

# .NET 4.6.1
mkdir -p ~/.cache/winetricks/dotnet461
cd ~/.cache/winetricks/dotnet461
wget --no-proxy --no-check-certificate -O NDP461-KB3102436-x86-x64-AllOS-ENU.exe \
  "https://download.microsoft.com/download/E/4/1/E4173890-A24A-4936-9FC9-AF930FE3FA40/NDP461-KB3102436-x86-x64-AllOS-ENU.exe"
```

#### 4c. 安装.NET（按依赖链顺序）

```bash
export WINEPREFIX=/mnt/hdd/wine-{name}
export DISPLAY=:99
unset HTTP_PROXY HTTPS_PROXY http_proxy https_proxy  # 代理会干扰winetricks

winetricks -q dotnet45    # 自动装4.0前置
winetricks -q dotnet46    # 需要4.5前置
winetricks -q dotnet461   # 需要4.6前置
```

安装耗时约10-15分钟。ole/ifproxy错误是Wine正常的非致命日志。

#### 4d. 验证安装

```bash
WINEPREFIX=/mnt/hdd/wine-{name} wine reg query \
  "HKLM\Software\Microsoft\NET Framework Setup\NDP\v4\Full" /v Version
# 应输出: Version REG_SZ 4.6.01055
```

### 5. 传输项目文件

**不要用zip！中文文件名会乱码。**

```bash
# 方法1: scp -r 直接从Windows拷贝（推荐）
scp -r -o StrictHostKeyChecking=no \
  "administrator@192.168.0.107:J:/项目目录/" /mnt/hdd/DyServer/

# 方法2: 如果必须用zip，解压后手动重命名乱码文件
```

注意：GPUCache等文件可能被Windows锁定导致scp部分失败，非关键文件可忽略。

### 6. 测试运行

```bash
WINEPREFIX=/mnt/hdd/wine-dyserver DISPLAY=:99 \
  wine /mnt/hdd/DyServer/DyServer.exe
```

观察输出，如果崩溃看err日志判断原因。

### 7. 配置systemd常驻服务

**重要：不能用简单的 `ExecStart=wine program.exe`！** Wine会fork出多个子进程（wineserver, CefSharp子进程等），systemd的Type=simple无法正确追踪主进程状态。需要watchdog包装脚本。

#### 7a. Xvfb systemd service

```ini
# /etc/systemd/system/xvfb.service
[Unit]
Description=Xvfb Virtual Display :99
Before=dyserver.service

[Service]
Type=simple
ExecStart=/usr/bin/Xvfb :99 -screen 0 1024x768x24
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```

#### 7b. Watchdog包装脚本

```bash
#!/bin/bash
# /mnt/hdd/DyServer/watchdog.sh
# 监控DyServer.exe进程，崩溃后自动重启

export WINEPREFIX=/mnt/hdd/wine-dyserver
export DISPLAY=:99
export WINEDEBUG=-all
export WINEDLLOVERRIDES="mscoree=d;mshtml=d"  # 禁用Gecko/Mono弹窗

APP=/mnt/hdd/DyServer/DyServer.exe
LOG=/mnt/hdd/DyServer/watchdog.log

while true; do
    echo "$(date): Starting DyServer..." >> "$LOG"
    wine "$APP" >> "$LOG" 2>&1
    EXIT_CODE=$?
    echo "$(date): DyServer exited with code $EXIT_CODE" >> "$LOG"
    sleep 3
done
```

#### 7c. DyServer systemd service

```ini
# /etc/systemd/system/dyserver.service
[Unit]
Description=DyServer - 抖店客服自动回复
After=network.target xvfb.service
Requires=xvfb.service

[Service]
Type=simple
User=simon
ExecStart=/bin/bash /mnt/hdd/DyServer/watchdog.sh
Restart=always
RestartSec=5
KillMode=control-group
KillSignal=SIGTERM
TimeoutStopSec=30

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable xvfb dyserver
sudo systemctl start xvfb
sudo systemctl start dyserver
```

#### 7d. systemd + Wine 踩坑

| 坑 | 原因 | 解决 |
|----|------|------|
| service显示active但进程已死 | wine fork后systemd只追踪shell wrapper | 用watchdog脚本监控实际进程PID |
| service卡在deactivating | wineserver不响应SIGTERM，子进程不退出 | KillMode=control-group + TimeoutStopSec=30 |
| 重启后旧wineserver残留 | wineserver独立于主进程生命周期 | watchdog启动前先 `wineserver -k` 清理 |
| watchdog日志无限增长 | 每次重启追加日志 | 配合logrotate或定期truncate |

## 已知问题

### CefSharp在Wine下 — 确认不可行

**实测结论：DyServer.exe (.NET Framework 4.6.1 + CefSharp + WinForms) 在Wine 9.0下无法运行。**

- 程序启动后5秒内崩溃，exit code 1
- 崩溃循环：watchdog每3秒重启一次，每次都崩溃
- 错误日志关键信息：
  - `CoGetContextToken apartment not initialised` — COM初始化失败
  - `RoGetActivationFactory Failed to find library for Windows.Foundation.Diagnostics.AsyncCausalityTracer` — WinRT API不可用
  - ALSA音频设备未找到（无音频硬件）
  - ntlm_auth未安装（NTLM认证缺失）
- **早期误判**：首次手动运行时看到CefSharp子进程（gpu-process, network-service, renderer等）启动，以为程序正常运行了3分钟。实际上DyServer.exe主进程可能早已崩溃，只是CefSharp子进程还在后台存活。必须用 `pgrep -af DyServer` 确认主进程存在，不能只看子进程。

### 不可行的组合（实测确认）

| 组合 | Wine可行性 | 实测结果 |
|------|-----------|---------|
| .NET Framework 4.x + CefSharp + WinForms | ❌ 不可行 | DyServer.exe: 5秒内崩溃exit 1 |
| .NET Framework 4.x + WinForms (无CefSharp) | ⚠️ 可能可行 | 未测试，但COM错误可能仍导致崩溃 |

### 可行的替代方案

1. **留在3号Windows做常驻**（最稳定）— NSSM注册服务+开机自启+崩溃重启
2. **Linux QEMU/KVM轻量Windows VM**（2-4GB RAM，100%兼容）
3. Wine仅适用于Console类型.NET程序，GUI+CefSharp组合不可行

### 资源占用预估
| 场景 | 内存 | CPU |
|------|------|-----|
| Wine空闲 | ~200-300MB | <1% |
| Wine+CefSharp运行 | 500MB-1.5GB | 空闲<1%，处理5-15% |
| 12店铺群控 | 可能到2GB+ | 偶发峰值 |

### 代理干扰
本系统代理127.0.0.1:7890会导致：
- wget SSL证书验证失败
- web.archive.org连接超时
- 解决：unset代理 + --no-proxy + --no-check-certificate

## DyServer特定信息

- **Wine Prefix**: /mnt/hdd/wine-dyserver
- **项目路径**: /mnt/hdd/DyServer/
- **.NET版本**: 4.6.01055 (已验证安装成功)
- **店铺数据**: Cache/0, Cache/66-77 (13个店铺)
- **数据库**: sdb.db (SQLite)
- **配置**: setting.ini (UserName=sun66322)
- **Wine测试结果**: ❌ 失败 — CefSharp+WinForms在Wine下崩溃，exit code 1
- **最终方案**: 待定（建议留在3号Windows做常驻）
