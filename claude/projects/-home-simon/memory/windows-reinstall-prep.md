---
name: Windows重装前备份操作手册
description: 192.168.0.107 主机重装系统前的完整备份步骤，供 Windows 端 Claude Code 逐步执行
type: project
originSessionId: 1ce41df1-c7c0-4278-91c5-b1661ceb7364
---
# Windows 主机重装前备份操作手册 (192.168.0.107)

**目标**: 重装系统前，将所有重要数据、配置、软件信息完整备份到 J 盘，确保重装后可按清单恢复。

**执行环境**: Windows 10, Administrator 用户, J 盘为备份目标

---

## 第一步：创建备份目录结构

在 J 盘建立清晰的目录结构：

```powershell
New-Item -ItemType Directory -Force -Path "J:\Backup-2026-05"
New-Item -ItemType Directory -Force -Path "J:\Backup-2026-05\Desktop"
New-Item -ItemType Directory -Force -Path "J:\Backup-2026-05\Documents"
New-Item -ItemType Directory -Force -Path "J:\Backup-2026-05\UserProfile"
New-Item -ItemType Directory -Force -Path "J:\Backup-2026-05\AppConfig"
New-Item -ItemType Directory -Force -Path "J:\Backup-2026-05\DevConfig"
New-Item -ItemType Directory -Force -Path "J:\Backup-2026-05\Registry"
New-Item -ItemType Directory -Force -Path "J:\Backup-2026-05\SoftwareList"
New-Item -ItemType Directory -Force -Path "J:\Backup-2026-05\Scripts"
```

---

## 第二步：导出已安装软件清单

这一步很关键——记录当前装了什么，重装后才知道缺什么。

```powershell
# 2.1 导出已安装程序列表（含版本和安装日期）
Get-ItemProperty HKLM:\Software\Wow6432Node\Microsoft\Windows\CurrentVersion\Uninstall\* |
    Select-Object DisplayName, DisplayVersion, Publisher, InstallDate, InstallLocation |
    Where-Object { $_.DisplayName } |
    Sort-Object DisplayName |
    Export-Csv -Path "J:\Backup-2026-05\SoftwareList\installed-programs-64bit.csv" -Encoding UTF8

Get-ItemProperty HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\* |
    Select-Object DisplayName, DisplayVersion, Publisher, InstallDate, InstallLocation |
    Where-Object { $_.DisplayName } |
    Sort-Object DisplayName |
    Export-Csv -Path "J:\Backup-2026-05\SoftwareList\installed-programs-32bit.csv" -Encoding UTF8

# 2.2 导出用户级安装的程序
Get-ItemProperty HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\* |
    Select-Object DisplayName, DisplayVersion, Publisher, InstallDate, InstallLocation |
    Where-Object { $_.DisplayName } |
    Sort-Object DisplayName |
    Export-Csv -Path "J:\Backup-2026-05\SoftwareList\installed-programs-user.csv" -Encoding UTF8

# 2.3 导出 Windows 功能列表
Get-WindowsOptionalFeature -Online | Where-Object { $_.State -eq "Enabled" } |
    Select-Object FeatureName |
    Export-Csv -Path "J:\Backup-2026-05\SoftwareList\windows-features.csv" -Encoding UTF8

# 2.4 导出已安装的 Windows 更新
Get-HotFix | Sort-Object InstalledOn -Descending |
    Export-Csv -Path "J:\Backup-2026-05\SoftwareList\windows-updates.csv" -Encoding UTF8
```

---

## 第三步：备份注册表关键项

注册表包含 PATH、启动项、文件关联等重要配置，必须导出。

```powershell
# 3.1 导出系统 PATH
$sysPath = (Get-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Environment").Path
$sysPath | Out-File -FilePath "J:\Backup-2026-05\Registry\system-path.txt" -Encoding UTF8

# 3.2 导出用户 PATH
$userPath = (Get-ItemProperty -Path "HKCU:\Environment").Path
$userPath | Out-File -FilePath "J:\Backup-2026-05\Registry\user-path.txt" -Encoding UTF8

# 3.3 导出所有开机启动项（注册表中的）
reg export "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Run" "J:\Backup-2026-05\Registry\startup-hklm.reg" /y
reg export "HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Run" "J:\Backup-2026-05\Registry\startup-hkcu.reg" /y

# 3.4 导出环境变量（完整）
Get-ChildItem Env: | Sort-Object Name |
    Export-Csv -Path "J:\Backup-2026-05\Registry\environment-variables.csv" -Encoding UTF8

# 3.5 导出文件关联（可选，体积较大）
# reg export "HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\FileExts" "J:\Backup-2026-05\Registry\file-associations.reg" /y

# 3.6 导出 Windows 服务配置（启动类型等）
Get-Service | Select-Object Name, DisplayName, Status, StartType |
    Export-Csv -Path "J:\Backup-2026-05\Registry\services.csv" -Encoding UTF8
```

---

## 第四步：备份用户数据

这是最重要的部分，数据丢了无法恢复。

```powershell
# 4.1 桌面（脚本、文档、项目、安装包都在这里）
robocopy "C:\Users\Administrator\Desktop" "J:\Backup-2026-05\Desktop" /E /COPY:DAT /R:3 /W:5 /LOG:"J:\Backup-2026-05\Desktop-robocopy.log"

# 4.2 文档
robocopy "C:\Users\Administrator\Documents" "J:\Backup-2026-05\Documents" /E /COPY:DAT /R:3 /W:5 /LOG:"J:\Backup-2026-05\Documents-robocopy.log"

# 4.3 下载目录（可能有安装包）
robocopy "C:\Users\Administrator\Downloads" "J:\Backup-2026-05\UserProfile\Downloads" /E /COPY:DAT /R:3 /W:5 /LOG:"J:\Backup-2026-05\Downloads-robocopy.log"

# 4.4 图片
robocopy "C:\Users\Administrator\Pictures" "J:\Backup-2026-05\UserProfile\Pictures" /E /COPY:DAT /R:3 /W:5

# 4.5 PowerShell 配置
robocopy "C:\Users\Administrator\WindowsPowerShell" "J:\Backup-2026-05\UserProfile\WindowsPowerShell" /E /COPY:DAT /R:3 /W:5
```

---

## 第五步：备份开发环境配置

```powershell
# 5.1 Claude Code 配置
robocopy "C:\Users\Administrator\.claude" "J:\Backup-2026-05\DevConfig\.claude" /E /COPY:DAT /R:3 /W:5

# 5.2 Git 配置
Copy-Item "C:\Users\Administrator\.gitconfig" "J:\Backup-2026-05\DevConfig\.gitconfig" -Force
Copy-Item "C:\Users\Administrator\.git-credentials" "J:\Backup-2026-05\DevConfig\.git-credentials" -Force -ErrorAction SilentlyContinue

# 5.3 npm 全局包列表
npm list -g --depth=0 > "J:\Backup-2026-05\DevConfig\npm-global-packages.txt" 2>&1

# 5.4 pip 包列表（两个 Python 版本）
C:\Python314\Scripts\pip.exe freeze > "J:\Backup-2026-05\DevConfig\pip314-packages.txt" 2>&1
C:\Python311\Scripts\pip.exe freeze > "J:\Backup-2026-05\DevConfig\pip311-packages.txt" 2>&1

# 5.5 nvm 配置
robocopy "C:\Users\Administrator\.nvm" "J:\Backup-2026-05\DevConfig\.nvm" /E /COPY:DAT /R:3 /W:5

# 5.6 npm 全局目录
robocopy "C:\Users\Administrator\.npm-global" "J:\Backup-2026-05\DevConfig\.npm-global" /E /COPY:DAT /R:3 /W:5

# 5.7 Cargo/Rust 配置
robocopy "C:\Users\Administrator\.cargo" "J:\Backup-2026-05\DevConfig\.cargo" /E /COPY:DAT /R:3 /W:5
Copy-Item "C:\Users\Administrator\.rustup" -Destination "J:\Backup-2026-05\DevConfig\.rustup" -Recurse -Force -ErrorAction SilentlyContinue

# 5.8 .local 目录
robocopy "C:\Users\Administrator\.local" "J:\Backup-2026-05\DevConfig\.local" /E /COPY:DAT /R:3 /W:5

# 5.9 SSH 密钥（重要！）
robocopy "C:\Users\Administrator\.ssh" "J:\Backup-2026-05\DevConfig\.ssh" /E /COPY:DAT /R:3 /W:5
```

---

## 第六步：备份应用配置

各软件的配置文件散落在不同位置，需要逐个备份。

```powershell
# 6.1 Clash Verge 配置
robocopy "C:\Users\Administrator\AppData\Roaming\io.github.clash-verge-rev.clash-verge-rev" "J:\Backup-2026-05\AppConfig\ClashVerge" /E /COPY:DAT /R:3 /W:5

# 6.2 Proxifier 配置
robocopy "C:\Users\Administrator\AppData\Roaming\Proxifier" "J:\Backup-2026-05\AppConfig\Proxifier" /E /COPY:DAT /R:3 /W:5
# Proxifier 也可能在安装目录
robocopy "D:\Program Files (x86)\Proxifier" "J:\Backup-2026-05\AppConfig\Proxifier-InstallDir" /E /COPY:DAT /R:3 /W:5 -ErrorAction SilentlyContinue

# 6.3 Quicker 配置
robocopy "C:\Users\Administrator\AppData\Roaming\Quicker" "J:\Backup-2026-05\AppConfig\Quicker" /E /COPY:DAT /R:3 /W:5

# 6.4 ShadowBot 配置
robocopy "C:\Users\Administrator\AppData\Roaming\ShadowBot" "J:\Backup-2026-05\AppConfig\ShadowBot" /E /COPY:DAT /R:3 /W:5
robocopy "C:\Program Files\ShadowBot" "J:\Backup-2026-05\AppConfig\ShadowBot-InstallDir" /E /COPY:DAT /R:3 /W:5

# 6.5 OneCommander 配置
robocopy "C:\Users\Administrator\AppData\Roaming\OneCommander" "J:\Backup-2026-05\AppConfig\OneCommander" /E /COPY:DAT /R:3 /W:5
robocopy "C:\Users\Administrator\AppData\Local\OneCommander" "J:\Backup-2026-05\AppConfig\OneCommander-Local" /E /COPY:DAT /R:3 /W:5

# 6.6 Ditto 剪贴板配置
robocopy "C:\Users\Administrator\AppData\Roaming\Ditto" "J:\Backup-2026-05\AppConfig\Ditto" /E /COPY:DAT /R:3 /W:5

# 6.7 reWASD 手柄配置
robocopy "C:\Users\Administrator\Documents\reWASD" "J:\Backup-2026-05\AppConfig\reWASD" /E /COPY:DAT /R:3 /W:5

# 6.8 chfsgui 共享配置
Copy-Item "D:\chfsgui\release\chfsgui.ini" "J:\Backup-2026-05\AppConfig\chfsgui.ini" -Force -ErrorAction SilentlyContinue
Copy-Item "D:\chfsgui\release\chfsgui.yaml" "J:\Backup-2026-05\AppConfig\chfsgui.yaml" -Force -ErrorAction SilentlyContinue

# 6.9 Chrome 书签和配置
robocopy "C:\Users\Administrator\AppData\Local\Google\Chrome\User Data\Default" "J:\Backup-2026-05\AppConfig\Chrome-Default" /E /COPY:DAT /R:3 /W:5 /XD "Cache" "Code Cache" "Service Worker"

# 6.10 Navicat 配置
robocopy "C:\Users\Administrator\AppData\Roaming\PremiumSoft" "J:\Backup-2026-05\AppConfig\Navicat" /E /COPY:DAT /R:3 /W:5

# 6.11 WinRAR 配置
Copy-Item "C:\Users\Administrator\AppData\Roaming\WinRAR\rarreg.key" "J:\Backup-2026-05\AppConfig\rarreg.key" -Force -ErrorAction SilentlyContinue

# 6.12 微信聊天记录（重要，体积大，按需）
robocopy "E:\Program Files (x86)\Weixin\Files" "J:\Backup-2026-05\AppConfig\WeChat-Files" /E /COPY:DAT /R:3 /W:5 /XD "Cache" -ErrorAction SilentlyContinue
# 微信文档目录
robocopy "C:\Users\Administrator\Documents\WeChat Files" "J:\Backup-2026-05\AppConfig\WeChat-Docs" /E /COPY:DAT /R:3 /W:5 -ErrorAction SilentlyContinue

# 6.13 Ollama 模型（体积很大，按需备份）
# robocopy "D:\Users\Administrator\AppData\Local\Programs\Ollama" "J:\Backup-2026-05\AppConfig\Ollama" /E /COPY:DAT /R:3 /W:5
# 模型数据在 OLLAMA_MODELS 指定的目录，检查：
# $ollamaDir = [System.Environment]::GetEnvironmentVariable("OLLAMA_MODELS", "User")
# if ($ollamaDir) { Write-Host "Ollama models at: $ollamaDir" }

# 6.14 WSL 发行版（如果用了 WSL）
wsl --list --verbose > "J:\Backup-2026-05\AppConfig\wsl-distros.txt" 2>&1
# 导出 WSL 发行版（按需，体积大）：
# wsl --export Ubuntu "J:\Backup-2026-05\AppConfig\ubuntu-wsl.tar"
```

---

## 第七步：备份 MySQL 数据库

```powershell
# 7.1 导出所有数据库列表
C:\tools\mysql\current\bin\mysql.exe -u root -p -e "SHOW DATABASES;" > "J:\Backup-2026-05\DevConfig\mysql-databases.txt" 2>&1

# 7.2 逐个导出数据库（替换 YOUR_PASSWORD 和 DB_NAME）
# C:\tools\mysql\current\bin\mysqldump.exe -u root -pYOUR_PASSWORD --databases DB_NAME > "J:\Backup-2026-05\DevConfig\mysql-DB_NAME.sql"

# 7.3 或者一次性导出所有数据库
# C:\tools\mysql\current\bin\mysqldump.exe -u root -pYOUR_PASSWORD --all-databases > "J:\Backup-2026-05\DevConfig\mysql-all-databases.sql"
```

---

## 第八步：备份计划任务和 Windows 服务

```powershell
# 8.1 导出所有计划任务
schtasks /query /fo CSV /v > "J:\Backup-2026-05\Registry\scheduled-tasks.csv"

# 8.2 导出非默认的自定义计划任务（筛选掉系统的）
schtasks /query /fo CSV /v |
    Where-Object { $_ -notmatch "\\Microsoft\\" } |
    Out-File "J:\Backup-2026-05\Registry\scheduled-tasks-custom.csv" -Encoding UTF8
```

---

## 第九步：备份网络配置

```powershell
# 9.1 导出网络适配器配置
Get-NetIPConfiguration | Export-Csv "J:\Backup-2026-05\Registry\network-config.csv" -Encoding UTF8

# 9.2 导出 hosts 文件
Copy-Item "C:\Windows\System32\drivers\etc\hosts" "J:\Backup-2026-05\Registry\hosts" -Force

# 9.3 导出 DNS 配置
Get-DnsClientServerAddress | Export-Csv "J:\Backup-2026-05\Registry\dns-config.csv" -Encoding UTF8

# 9.4 导出 WiFi 密码（如果有）
netsh wlan export profile key=clear folder="J:\Backup-2026-05\Registry\WiFi"
```

---

## 第十步：验证备份完整性

所有备份完成后，必须验证关键文件是否存在且非空。

```powershell
Write-Host "========== 备份验证 =========="

$checks = @(
    @{ Name = "桌面备份"; Path = "J:\Backup-2026-05\Desktop" },
    @{ Name = "文档备份"; Path = "J:\Backup-2026-05\Documents" },
    @{ Name = "SSH密钥"; Path = "J:\Backup-2026-05\DevConfig\.ssh" },
    @{ Name = "Git配置"; Path = "J:\Backup-2026-05\DevConfig\.gitconfig" },
    @{ Name = "Claude配置"; Path = "J:\Backup-2026-05\DevConfig\.claude" },
    @{ Name = "系统PATH"; Path = "J:\Backup-2026-05\Registry\system-path.txt" },
    @{ Name = "用户PATH"; Path = "J:\Backup-2026-05\Registry\user-path.txt" },
    @{ Name = "启动项(系统)"; Path = "J:\Backup-2026-05\Registry\startup-hklm.reg" },
    @{ Name = "启动项(用户)"; Path = "J:\Backup-2026-05\Registry\startup-hkcu.reg" },
    @{ Name = "软件清单(64位)"; Path = "J:\Backup-2026-05\SoftwareList\installed-programs-64bit.csv" },
    @{ Name = "Clash配置"; Path = "J:\Backup-2026-05\AppConfig\ClashVerge" },
    @{ Name = "Chrome书签"; Path = "J:\Backup-2026-05\AppConfig\Chrome-Default" },
    @{ Name = "hosts文件"; Path = "J:\Backup-2026-05\Registry\hosts" }
)

foreach ($check in $checks) {
    $exists = Test-Path $check.Path
    $size = if ($exists) {
        $item = Get-Item $check.Path
        if ($item.PSIsContainer) {
            (Get-ChildItem $check.Path -Recurse | Measure-Object -Property Length -Sum).Sum / 1MB
        } else {
            $item.Length / 1MB
        }
    } else { 0 }
    $status = if ($exists -and $size -gt 0) { "OK" } elseif ($exists) { "EMPTY" } else { "MISSING" }
    Write-Host "$status | $($check.Name) | $([math]::Round($size, 2)) MB"
}

Write-Host "========== 验证完成 =========="
```

---

## 第十一步：生成备份摘要

```powershell
# 统计备份总大小
$totalSize = (Get-ChildItem "J:\Backup-2026-05" -Recurse | Measure-Object -Property Length -Sum).Sum / 1GB
Write-Host "备份总大小: $([math]::Round($totalSize, 2)) GB"

# 列出备份目录树
tree "J:\Backup-2026-05" /F > "J:\Backup-2026-05\backup-tree.txt"

# 生成摘要文件
$summary = @"
备份时间: $(Get-Date -Format "yyyy-MM-dd HH:mm:ss")
备份位置: J:\Backup-2026-05
备份总大小: $([math]::Round($totalSize, 2)) GB
主机: 192.168.0.107
用户: Administrator
系统: Windows 10 (19044.7184)

目录说明:
- Desktop/          桌面文件
- Documents/        文档
- UserProfile/      下载、图片、PS配置
- AppConfig/        各应用配置文件
- DevConfig/        开发环境配置（.claude, .ssh, .gitconfig, pip, npm等）
- Registry/         注册表导出（PATH, 启动项, 环境变量, hosts, WiFi等）
- SoftwareList/     已安装软件清单
- Scripts/          恢复脚本（待创建）
"@
$summary | Out-File "J:\Backup-2026-05\README.txt" -Encoding UTF8
```

---

## 第十二步：创建恢复脚本（重装后用）

在备份目录中预置恢复脚本，重装后可直接运行。

```powershell
# 12.1 创建恢复 PATH 的脚本
$restorePathScript = @'
# restore-path.ps1 - 重装后恢复环境变量
$sysPath = Get-Content "J:\Backup-2026-05\Registry\system-path.txt" -Raw
Set-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Environment" -Name Path -Value $sysPath.Trim()

$userPath = Get-Content "J:\Backup-2026-05\Registry\user-path.txt" -Raw
Set-ItemProperty -Path "HKCU:\Environment" -Name Path -Value $userPath.Trim()

Write-Host "PATH 已恢复，请注销后生效"
'@
$restorePathScript | Out-File "J:\Backup-2026-05\Scripts\restore-path.ps1" -Encoding UTF8

# 12.2 创建恢复启动项的脚本
$restoreStartupScript = @'
# restore-startup.ps1 - 重装后恢复开机启动项
# 注意：需要各软件已安装才能生效
$regFile = "J:\Backup-2026-05\Registry\startup-hkcu.reg"
if (Test-Path $regFile) {
    reg import $regFile
    Write-Host "用户启动项已恢复"
}
$regFile = "J:\Backup-2026-05\Registry\startup-hklm.reg"
if (Test-Path $regFile) {
    # 系统级启动项需要管理员权限
    Start-Process reg -ArgumentList "import", $regFile -Verb RunAs
    Write-Host "系统启动项已恢复（需管理员确认）"
}
'@
$restoreStartupScript | Out-File "J:\Backup-2026-05\Scripts\restore-startup.ps1" -Encoding UTF8

# 12.3 创建恢复用户数据的脚本
$restoreDataScript = @'
# restore-data.ps1 - 重装后恢复用户数据
# 注意：确认目标目录正确后再运行

# 恢复桌面
robocopy "J:\Backup-2026-05\Desktop" "C:\Users\Administrator\Desktop" /E /COPY:DAT /R:3 /W:5

# 恢复文档
robocopy "J:\Backup-2026-05\Documents" "C:\Users\Administrator\Documents" /E /COPY:DAT /R:3 /W:5

# 恢复 SSH 密钥
robocopy "J:\Backup-2026-05\DevConfig\.ssh" "C:\Users\Administrator\.ssh" /E /COPY:DAT /R:3 /W:5

# 恢复 Git 配置
Copy-Item "J:\Backup-2026-05\DevConfig\.gitconfig" "C:\Users\Administrator\.gitconfig" -Force

# 恢复 Claude 配置
robocopy "J:\Backup-2026-05\DevConfig\.claude" "C:\Users\Administrator\.claude" /E /COPY:DAT /R:3 /W:5

# 恢复 PowerShell 配置
robocopy "J:\Backup-2026-05\UserProfile\WindowsPowerShell" "C:\Users\Administrator\WindowsPowerShell" /E /COPY:DAT /R:3 /W:5

# 恢复 hosts 文件
Copy-Item "J:\Backup-2026-05\Registry\hosts" "C:\Windows\System32\drivers\etc\hosts" -Force

Write-Host "用户数据恢复完成"
'@
$restoreDataScript | Out-File "J:\Backup-2026-05\Scripts\restore-data.ps1" -Encoding UTF8

# 12.4 创建恢复应用配置的脚本
$restoreAppConfigScript = @'
# restore-appconfig.ps1 - 重装后恢复应用配置
# 注意：需要各软件已安装后再运行

# Clash Verge
robocopy "J:\Backup-2026-05\AppConfig\ClashVerge" "C:\Users\Administrator\AppData\Roaming\io.github.clash-verge-rev.clash-verge-rev" /E /COPY:DAT /R:3 /W:5

# Proxifier
robocopy "J:\Backup-2026-05\AppConfig\Proxifier" "C:\Users\Administrator\AppData\Roaming\Proxifier" /E /COPY:DAT /R:3 /W:5

# Quicker
robocopy "J:\Backup-2026-05\AppConfig\Quicker" "C:\Users\Administrator\AppData\Roaming\Quicker" /E /COPY:DAT /R:3 /W:5

# Ditto
robocopy "J:\Backup-2026-05\AppConfig\Ditto" "C:\Users\Administrator\AppData\Roaming\Ditto" /E /COPY:DAT /R:3 /W:5

# OneCommander
robocopy "J:\Backup-2026-05\AppConfig\OneCommander" "C:\Users\Administrator\AppData\Roaming\OneCommander" /E /COPY:DAT /R:3 /W:5

# Navicat
robocopy "J:\Backup-2026-05\AppConfig\Navicat" "C:\Users\Administrator\AppData\Roaming\PremiumSoft" /E /COPY:DAT /R:3 /W:5

Write-Host "应用配置恢复完成"
'@
$restoreAppConfigScript | Out-File "J:\Backup-2026-05\Scripts\restore-appconfig.ps1" -Encoding UTF8
```

---

## 执行注意事项

1. **以管理员身份运行 PowerShell** — 注册表导出、hosts 备份等需要管理员权限
2. **逐步执行，不要一次性跑完** — 每步完成后检查输出，确认无报错再继续
3. **微信聊天记录和 Ollama 模型体积很大** — 确认 J 盘空间充足（建议 100GB+ 可用空间）
4. **robocopy 的退出码** — 0-7 都是正常的，8+ 才表示有错误
5. **Chrome 备份排除了缓存目录** — 只保留书签、密码、扩展等关键数据
6. **MySQL 需要手动输入密码** — 或者确认密码后写入脚本
7. **WSL 导出体积很大** — 按需决定是否导出整个发行版
8. **备份完成后不要急着格式化** — 先用验证脚本确认关键数据都在

---

## 重装后恢复顺序（快速参考）

1. 装完系统，先开 SSH
2. 装 Chrome
3. 装 Clash Verge + Proxifier → 恢复网络 → 运行 `restore-appconfig.ps1` 中的 Clash/Proxifier 部分
4. 装 Git → 恢复 `.gitconfig` 和 `.ssh`
5. 装 Python 3.14 + 3.11 → `pip install -r` 恢复包
6. 装 Node.js → `npm install -g` 恢复全局包
7. 装 VC++ 运行时合集
8. 运行 `restore-path.ps1` 恢复 PATH
9. 按需装其他软件
10. 运行 `restore-startup.ps1` 恢复启动项
11. 运行 `restore-data.ps1` 恢复用户数据
12. 运行 `restore-appconfig.ps1` 恢复应用配置
13. 恢复 WiFi 密码：`netsh wlan add profile filename="J:\Backup-2026-05\Registry\WiFi\*.xml"`