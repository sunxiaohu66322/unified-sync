---
name: captcha-alert
description: 验证码/登录失败转人工提醒系统 — Linux弹出登录页 + 3号Windows渐进音量+确认弹窗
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

1. **AI无法通过任何验证码系统。** 碰到验证码必须：立即暂停→不得尝试绕过→调用提醒→等待人工确认
2. **不要自动打开VNC！** 主人自己会开VNC，程序只需在Linux桌面弹出登录页 + Windows端报警提醒。
3. **只要不确定是不是验证码，就当验证码处理，转人工。**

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

调用后：
1. **Linux桌面弹出登录页面**：`xdg-open` 打开抖店登录URL（`https://fxg.jinritemai.com/login/common`）
2. **3号Windows渐进响铃**：Alarm01.wav，音量从10%递增到100%，无限循环直到确认
3. **3号Windows确认弹窗**：WScript.Shell Popup阻塞式弹窗，点确定后停止报警音乐

**⚠️ 不要自动打开VNC！** 主人自己会开VNC看画面。

## 实现脚本（3号Windows）

| 脚本 | 作用 |
|------|------|
| `C:\Users\Administrator\start_login_alarm.ps1` | 渐进音量循环播放Alarm01.wav，PID写入login_alarm_pid.txt |
| `C:\Users\Administrator\stop_login_alarm.ps1` | 读PID文件杀报警进程+兜底orphan清理 |
| `C:\Users\Administrator\login_confirm_dialog.ps1` | WScript.Shell Popup阻塞弹窗，确认后调stop脚本 |
| `C:\Users\Administrator\launch_login_alert.ps1` | 一键启动：WMI启动报警进程 + 计划任务启动弹窗 |
| `C:\Users\Administrator\kill_all_alarms.ps1` | 紧急停止：杀所有报警相关进程 |

## Python调用方式

```python
from cookie_keeper import alert_login_failed, alert_captcha

# 登录失败报警（Linux弹出登录页 + Windows渐进音量+弹窗）
alert_login_failed('shop_03')

# 验证码报警（复用同一套）
alert_captcha('shop_03')
```

## 关键技术点

1. **Linux端**用`xdg-open`在桌面弹出登录页面，主人通过VNC或直接在桌面看到
2. **报警音乐**用WMI创建独立进程（`Invoke-WmiMethod Win32_Process::Create`），SSH断开后进程不终止
3. **确认弹窗**用计划任务以Interactive用户运行，因为WMI创建的进程在Session 0，MessageBox无法显示在桌面
4. **弹窗确认后**自动调用`stop_login_alarm.ps1`杀掉报警进程
5. **不要自动启动VNC**——主人自己会开

## 验证码检测方法

在BrowserClaw/CDP snapshot中，以下特征表示可能遇到验证码：
- 页面出现滑块/拖拽元素
- 出现"请完成验证"、"人机验证"等文字
- 页面跳转到验证码专用URL
- GeeTest iframe出现（class包含"geetest"）
- 页面被遮罩覆盖，无法正常交互

## Windows远程进程启动（SSH→Windows）

从Linux SSH到Windows启动**持久化后台进程**（SSH断开后进程不死的），唯一可靠方式：

```powershell
# ✅ 正确：WMI创建进程，SSH断开后进程继续运行
$cmd = 'cmd.exe /c start /min powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Users\Administrator\script.ps1" -Arg1 "value"'
$proc = Invoke-WmiMethod -Class Win32_Process -Name Create -ArgumentList $cmd
# $proc.ReturnValue=0 表示成功，$proc.ProcessId 是cmd的PID

# ❌ 错误1：Start-Process在SSH session中引号嵌套地狱，且进程可能随SSH断开
# ❌ 错误2：& backgrounding 被 terminal() 拒绝
# ❌ 错误3：直接powershell -Command "Start-Process ..." 引号转义不可控
```

**PID文件必须用绝对路径** `C:\Users\Administrator\xxx_pid.txt`，不能用 `$env:TEMP`——SSH session的TEMP路径与桌面session不同（可能解析到D盘）。

## 登录失败报警系统（渐进音量+确认弹窗）

当抖店登录失败（非验证码场景）时，需要通知人工处理。**核心需求**：音乐越来越大不停，弹窗确认后音乐才停。

### 架构：一个完整脚本 + 计划任务启动

**最佳方案**：`login_alert_full.ps1` 合并音乐+弹窗，通过计划任务以交互式用户身份运行。

### 当前验证状态（2026-05-14）

**已验证可用的两进程方案**：
- 报警音乐：WMI创建 `start_login_alarm.ps1` 独立进程 ✅ 能响
- 确认弹窗：计划任务启动 `login_confirm_dialog.ps1` ✅ 能显示
- **但确认后停音乐尚未验证成功** — `login_confirm_dialog.ps1` 调用 `stop_login_alarm.ps1` 杀PID，需确认PID文件路径一致

**未验证的合并方案**：`login_alert_full.ps1`（Start-Job + Popup 合一）——理论上更优但未测试

### 关键发现

1. **中文乱码**：计划任务启动的PowerShell进程中，`WScript.Shell.Popup()` 的中文参数会显示乱码。**必须用英文文本**。
2. **SCP上传脚本会破坏变量**：直接SCP上传的.ps1文件可能导致PowerShell变量解析失败（`$taskName` 为Null等）。**必须用UTF-8 BOM编码上传**——在Linux端用Python写文件时加 `\xef\xbb\xbf` BOM头。
3. **SSH引号地狱**：通过SSH执行含引号/变量的PowerShell命令极度不可靠。**必须把逻辑写成.ps1脚本文件上传后用 `powershell -File` 执行**。
4. **`$env:TEMP` 不可靠**：SSH session的TEMP路径与桌面session不同（可能解析到D盘）。PID文件必须用绝对路径 `C:\Users\Administrator\xxx_pid.txt`。

### Windows端脚本文件（全部在 C:\Users\Administrator\）
| 脚本 | 作用 | 启动方式 |
|------|------|----------|
| start_login_alarm.ps1 | 渐进音量报警（无限循环，PID写入文件） | WMI创建进程 |
| stop_login_alarm.ps1 | 读PID文件杀报警进程+兜底扫描 | 被dialog调用 |
| login_confirm_dialog.ps1 | 阻塞弹窗(英文！)，确认后调stop | 计划任务(交互式session) |
| launch_login_alert.ps1 | SSH入口：WMI启报警+计划任务启弹窗 | SSH powershell -File |
| kill_all_alarms.ps1 | 紧急停止所有报警进程 | SSH powershell -File |

### 从Linux SSH启动
```bash
# 一条命令启动：渐进音乐 + 确认弹窗
ssh Administrator@192.168.0.107 'powershell -ExecutionPolicy Bypass -File C:\Users\Administrator\launch_login_alert.ps1 -ShopKey shop_03'

# 紧急停止所有报警
ssh Administrator@192.168.0.107 'powershell -ExecutionPolicy Bypass -File C:\Users\Administrator\kill_all_alarms.ps1'
```

### 待修复：cookie_keeper.py 集成
`do_login()` 返回False时需调用 `launch_login_alert.ps1`，且 `alert_captcha()` 需从WinRM迁移到SSH。

## 陷阱与教训

### 1. Session 0隔离问题
WMI创建的进程在Session 0运行，`MessageBox`/`WScript.Shell.Popup`无法显示在用户桌面。必须用**计划任务**以Interactive用户身份运行弹窗脚本。

### 2. SCP上传PS1脚本编码问题
Linux SCP上传的文件默认无BOM，PowerShell可能解析中文变量名为乱码（`$taskName`变成null）。解决方案：**用UTF-8 BOM编码**（`\xef\xbb\xbf`前缀），或脚本中只用英文。

### 3. SSH断开后进程存活
SSH启动的进程会随SSH断开而终止。报警音乐必须用WMI（`Invoke-WmiMethod Win32_Process::Create`）或`cmd /c start`创建独立进程。

### 4. play_alarm_loud.ps1 是无限循环！
`C:\Users\Administrator\play_alarm_loud.ps1` 使用 `while ($true)` 无限循环播放 Alarm01.wav。**它永远不会自己停止！**

**紧急停止方法：**
```powershell
powershell -File C:\Users\Administrator\kill_all_alarms.ps1
```

### 5. MessageBox弹窗会堆叠！
旧版captcha-alert每次调用都弹阻塞式MessageBox，如果主人没及时处理会堆叠。新版用WScript.Shell.Popup + launch_login_alert.ps1统一入口，避免重复弹窗。

### 6. CookieKeeper定时任务会触发captcha-alert
Windows上有12个CookieKeeper_shop_01~12计划任务 + DouDianCookieKeepAlive任务。这些任务启动Chrome访问抖店，如果遇到验证码就会调用captcha-alert。**在调试或非工作时间，应该禁用这些计划任务避免误触发。**

### 5. ✅ 登录失败时没有声音提醒（已修复 2026-05-14）
`cookie_keeper.py` 中 `do_login()` 返回 False 时，现在会调用 `alert_login_failed(shop_key)`，触发Linux桌面弹出登录页 + Windows渐进音量+确认弹窗。

### 6. 声音提醒太弱——Beep vs play_alarm_loud.ps1
当前 `cookie_keeper.py` 的 `alert_captcha()` 使用 `[Console]::Beep()` 6声短促蜂鸣（第367行），声音很小，容易被忽略。主人期望的是**无限循环+音量递增+持续不停**的效果，点确认弹窗后才停。

**已实现**：`start_login_alarm.ps1` + `login_confirm_dialog.ps1` 组合方案（见下方"登录失败报警系统"章节）

### 7. ✅ alert_captcha() 已从WinRM迁移到SSH（2026-05-14）
`alert_captcha()` 现在复用 `alert_login_failed()`，通过SSH调用 `launch_login_alert.ps1`，WinRM代码已完全清除。

### 8. ⚠️ Session 0隔离——SSH/WMI启动的进程无法显示桌面弹窗！
**这是最关键的陷阱！** 通过SSH或WMI (`Invoke-WmiMethod`) 在Windows上创建的进程运行在Session 0（服务session），而用户桌面在Session 1。在Session 0中调用的 `MessageBox.Show()`、`WScript.Shell.Popup()` 等弹窗**不会显示在用户桌面上**——进程会阻塞等待，但用户看不到任何东西。

**解决方案：用计划任务在交互式session中启动弹窗**
```powershell
# launch_confirm_dialog.ps1 — 通过计划任务在用户桌面session中启动弹窗
$taskName = "LoginAlertDialog"
Unregister-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue

$action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -File `"C:\Users\Administrator\login_confirm_dialog.ps1`" -ShopKey `"$ShopKey`""
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddSeconds(1)
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
$principal = New-ScheduledTaskPrincipal -UserId "Administrator" -LogonType Interactive -RunLevel Highest

Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Settings $settings -Principal $principal | Out-Null
Start-ScheduledTask -TaskName $taskName
# 5秒后清理任务条目（进程继续运行）
Start-Sleep -Seconds 5
Unregister-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
```

关键参数：`-LogonType Interactive` 让任务在用户桌面session中运行，`-RunLevel Highest` 确保有足够权限。

**注意**：音乐进程（`start_login_alarm.ps1`）不需要在交互式session中运行，WMI启动即可——MediaPlayer在Session 0也能正常播放声音。只有**弹窗**需要计划任务方式启动。

### 9. login_alert_full.ps1（合并方案）未验证
理论上把音乐(Start-Job)+弹窗放在同一脚本中，通过计划任务以交互式用户运行，弹窗在桌面显示、音乐在同进程Job中播放、确认后Stop-Job——是最优方案。但**实际测试中Start-Job在计划任务上下文中播放声音未验证**，当前使用的是两进程方案（WMI报警+计划任务弹窗），已验证报警能响、弹窗能显示。

### 10. SCP上传.ps1脚本会破坏PowerShell变量
直接SCP上传的.ps1文件可能导致PowerShell变量解析失败（`$taskName`为Null、参数绑定报错等）。原因是编码不匹配——PowerShell需要UTF-8 BOM才能正确解析含中文或特殊字符的脚本。

**正确做法**：在Linux端用Python写文件时加BOM头：
```python
with open(path, 'wb') as f:
    f.write(b'\xef\xbb\xbf')  # UTF-8 BOM
    f.write(content.encode('utf-8'))
```

### 11. 计划任务中弹窗中文乱码
通过计划任务启动的PowerShell进程中，`WScript.Shell.Popup()` 的中文参数会显示为乱码（即使脚本文件是UTF-8 BOM）。**解决方案：弹窗文本必须用英文**。

### 12. SSH执行PowerShell的引号地狱
通过SSH执行含引号/变量的PowerShell命令极度不可靠——单引号/双引号/转义在SSH→cmd→powershell三层嵌套中几乎不可能正确传递。**必须把逻辑写成.ps1脚本文件上传后用 `powershell -File` 执行**。任何 `-Command` 方式传复杂参数都是自找麻烦。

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
| 声音 | login_alert_full.ps1 渐进响铃（无限循环+音量递增+确认弹窗停） |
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
