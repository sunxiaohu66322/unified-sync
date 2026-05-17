---
name: captcha-alert
description: 验证码转人工提醒系统 — AI碰到验证码时触发3号Windows声音+VNC远程，让主人手动处理
triggers:
  - captcha
  - 验证码
  - 滑块
  - geetest
  - 人机验证
  - 图形验证
  - 点选验证
---

# 验证码转人工提醒系统

## 铁律（不可违反）

**AI无法通过任何验证码系统。** 碰到验证码必须：
1. **立即暂停**当前自动化操作
2. **不得尝试**自动识别/绕过/破解
3. **立即调用**提醒服务通知人工处理
4. **等待人工确认**通过后，才可继续自动化

## 验证码类型（全部转人工）

| 类型 | 说明 |
|------|------|
| 滑块验证 | 拼图滑块、轨迹验证 |
| 点选验证 | 按顺序点选文字/图片 |
| 图形验证码 | 扭曲字母数字 |
| 短信验证码 | 手机收验证码 |
| 人脸识别 | 实名认证 |
| 旋转验证 | 旋转图片到正 |

**原则：只要不确定是不是验证码，就当验证码处理，转人工。**

## 调用方式

```python
# Python调用（cookie_keeper中已集成）
from cookie_keeper import alert_captcha
alert_captcha('shop_03')  # shop_key是店铺标识

# 或通过HTTP API
import requests
requests.post('http://127.0.0.1:8091/captcha-alert', json={
    'site': 'shop_03',
    'url': 'https://fxg.jinritemai.com/...',
    'detail': '滑块验证'
})
```

## 提醒效果

调用后，3号Windows端会触发：
1. **渐进响铃**：Alarm05.wav，音量从10%递增到100%，3轮循环
2. **VNC弹窗**：用Windows**默认浏览器**（Tabby）打开 http://192.168.0.194:6080/vnc.html
3. **MessageBox弹窗**：显示验证码类型，主人确认后继续

## WinRM调用参数（关键！）

```python
import winrm
s = winrm.Session('https://192.168.0.107:5986/wsman',
    auth=('Administrator', 'Herm3s_W1nRM_2026!'),
    server_cert_validation='ignore')  # 字符串，不是False！
```

**⚠️ 必须是字符串 `'ignore'`，不是布尔值 `False`！**

## PowerShell提醒脚本

```powershell
param([string]$msg = "检测到验证码，请前往处理", [string]$title = "验证码提醒")

# 1. 用Windows默认浏览器打开VNC（Tabby！不是Edge！）
Start-Process "http://192.168.0.194:6080/vnc.html"
Start-Sleep 3

# 激活VNC窗口到前台
$shell = New-Object -ComObject Shell.Application
$wins = $shell.Windows()
for ($i = 0; $i -lt $wins.Count; $i++) {
    if ($wins.Item($i).FullName -like "*Tabby*" -or $wins.Item($i).LocationURL -like "*vnc*") {
        $wins.Item($i).Activate()
    }
}

# 2. 渐进响铃（异步，不阻塞）
Start-Job -ScriptBlock {
    $wav = 'C:\Windows\Media\Alarm05.wav'
    $player = New-Object System.Media.SoundPlayer $wav
    for ($round = 1; $round -le 3; $round++) {
        for ($p = 1; $p -le 4; $p++) {
            try { $player.PlaySync() } catch {}
            Start-Sleep -Milliseconds 600
        }
        Start-Sleep -Seconds 1
    }
}

# 3. 弹窗确认
Add-Type -AssemblyName PresentationFramework
$result = [System.Windows.MessageBox]::Show($msg, $title, 'OKCancel', 'Warning')
if ($result -eq 'Cancel') { throw "cancelled" }
```

## 验证码检测方法

在BrowserClaw/CDP snapshot中，以下特征表示可能遇到验证码：
- 页面出现滑块/拖拽元素
- 出现"请完成验证"、"人机验证"等文字
- 页面跳转到验证码专用URL
- GeeTest iframe出现（class包含"geetest"）
- 页面被遮罩覆盖，无法正常交互

## 陷阱与教训

### 1. play_alarm_loud.ps1 是无限循环！
`C:\Users\Administrator\play_alarm_loud.ps1` 使用 `while ($true)` 无限循环播放 Alarm01.wav，每2秒一次，音量递增到100%。**它永远不会自己停止！** `stop_alarm()` 函数通过匹配 `CommandLine -match 'play_alarm'` 来杀进程，但如果进程已脱离或命令行不匹配，就杀不掉。

**紧急停止方法：**
```powershell
# 杀掉所有报警PowerShell进程
Get-CimInstance Win32_Process -Filter "Name='powershell.exe' AND CommandLine LIKE '%play_alarm%'" | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
# 也杀匹配Alarm/Beep/Speech的
Get-CimInstance Win32_Process -Filter "Name='powershell.exe' AND CommandLine LIKE '%Alarm%'" | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
Get-CimInstance Win32_Process -Filter "Name='powershell.exe' AND CommandLine LIKE '%beep%'" | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
Get-CimInstance Win32_Process -Filter "Name='powershell.exe' AND CommandLine LIKE '%Speech%'" | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
```

### 2. MessageBox弹窗会堆叠！
captcha-alert服务每次调用都会在Windows上弹一个阻塞式MessageBox（`[System.Windows.MessageBox]::Show(..., 'OK', 'Warning')`），等待主人点OK。如果主人没及时处理，弹窗会每10分钟堆叠一个（cookie_keeper定时任务触发），导致Windows上同时存在多个弹窗进程。

**清理堆叠弹窗：**
```powershell
Get-CimInstance Win32_Process -Filter "Name='powershell.exe' AND CommandLine LIKE '%验证码提醒%'" | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
```

### 3. captcha-alert服务不会自动停止！
服务是systemd管理的常驻进程（`captcha-alert.service`），即使当前没有自动化任务在运行，它仍然在监听8091端口。之前的会话调用过 `POST /captcha-alert` 后，服务会一直运行。如果CookieKeeper等定时任务触发验证码检测，就会反复调用captcha-alert。

**不需要时手动停止：**
```bash
sudo systemctl stop captcha-alert
sudo systemctl disable captcha-alert
# 需要时重新启用：
sudo systemctl enable captcha-alert && sudo systemctl start captcha-alert
```

### 4. CookieKeeper定时任务会触发captcha-alert
Windows上有12个CookieKeeper_shop_01~12计划任务 + DouDianCookieKeepAlive任务。这些任务启动Chrome访问抖店，如果遇到验证码就会调用captcha-alert。**在调试或非工作时间，应该禁用这些计划任务避免误触发。**

## 服务信息

| 项目 | 值 |
|------|-----|
| HTTP API | http://127.0.0.1:8091/captcha-alert |
| 测试 | http://127.0.0.1:8091/test |
| 状态 | http://127.0.0.1:8091/status |
| 服务脚本 | /home/simon/scripts/captcha-alert/server.py |
| systemd | captcha-alert.service (开机自启) |
| 3号Windows | 192.168.0.107 (SSH连接，非WinRM) |
| VNC网页 | http://192.168.0.194:6080/vnc.html（需先 vnc-ondemand start-vnc） |
| VNC客户端 | 192.168.0.194:5901（RFB协议，密码123456。6080是websockify端口，VNC客户端不能连6080！） |
| 声音 | 3声Beep(800-1000Hz) + System.Speech语音播报 |
| 资产ID | A0312 |

## 完整工作流程

```
AI自动化运行
    ↓
检测到验证码（页面元素/行为判断）
    ↓
暂停当前自动化操作
    ↓
启动VNC访问层: vnc-ondemand start-vnc
    ↓
调用 alert_captcha(shop_key)
    ↓
3号Windows: 响铃 + VNC弹窗 + MessageBox
    ↓
主人听到/看到提醒
    ↓
主人通过VNC远程操作完成验证码
    ↓
关闭VNC访问层: vnc-ondemand stop-vnc（省~150MB）
    ↓
主人确认，AI继续自动化流程
```

**⚠️ VNC不再是常驻服务！** 1号Linux已切换到Xvfb常驻+VNC按需架构：
- 日常：仅Xvfb运行（~75MB），Chrome在Xvfb :1上运行，BrowserClaw正常操控
- 需要人工看画面时：`vnc-ondemand start-vnc` 启动x11vnc+websockify+xfwm4
- 用完后：`vnc-ondemand stop-vnc` 关闭VNC层省~150MB
- 脚本位置：`~/.local/bin/vnc-ondemand`
