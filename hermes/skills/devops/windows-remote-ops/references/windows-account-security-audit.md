# Windows 账户安全审计参考

排查幽灵账户、密码篡改、未授权账户创建的标准流程。

## 触发条件

- Administrator被禁用或密码被篡改
- 出现未知账户（如CodexSandboxOffline/Online）
- UltraVNC/VNC报密码策略冲突
- 系统重启后登录异常

## 审计步骤（必须用PS1脚本文件执行，避免$_被bash替换）

### 第一阶段：清理幽灵账户 + 恢复主账户

```powershell
# audit_phase1.ps1 — 写本地文件SCP到Windows执行

# 1. 列出所有本地账户
Write-Output "=== ALL LOCAL USERS ==="
Get-LocalUser | Format-Table Name, Enabled, PasswordRequired, PasswordNeverExpires, LastLogon

# 2. 删除幽灵账户（CodexSandbox是Claude Code沙盒机制创建的）
$ghostAccounts = @('CodexSandboxOffline', 'CodexSandboxOnline')
foreach ($acc in $ghostAccounts) {
    try {
        Remove-LocalUser -Name $acc -ErrorAction Stop
        Write-Output "DELETED: $acc"
    } catch {
        Write-Output "NOT_FOUND: $acc"
    }
}

# 3. 激活Administrator
Enable-LocalUser -Name Administrator
Set-LocalUser -Name Administrator -PasswordNeverExpires 1

# 4. 清除Administrator密码（设为空密码）
$emptyPassword = [System.Security.SecureString]::new()
Set-LocalUser -Name Administrator -Password $emptyPassword

# 5. 验证
Write-Output "=== VERIFICATION ==="
$admin = Get-LocalUser -Name Administrator
Write-Output "Administrator Enabled: $($admin.Enabled)"
Write-Output "Administrator PasswordRequired: $($admin.PasswordRequired)"
Write-Output "Administrator PasswordNeverExpires: $($admin.PasswordNeverExpires)"
```

### 第二阶段：根源排查

```powershell
# audit_phase2.ps1

# 1. 检查Winlogon注册表（AutoLogon凭据）
Write-Output "=== WINLOGON REGISTRY ==="
$winlogon = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon' -ErrorAction SilentlyContinue
Write-Output "AutoAdminLogon: $($winlogon.AutoAdminLogon)"
Write-Output "DefaultUserName: $($winlogon.DefaultUserName)"
Write-Output "DefaultPassword: $($winlogon.DefaultPassword)"
Write-Output "DefaultDomainName: $($winlogon.DefaultDomainName)"

# 2. 检查密码策略
Write-Output "=== PASSWORD POLICY ==="
# net accounts输出含中文，用cmd执行
net accounts

# 3. 检查Windows Hello强制密码策略
Write-Output "=== PASSWORDLESS DEVICE REGISTRY ==="
$pwdless = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\PasswordLess\Device' -ErrorAction SilentlyContinue
Write-Output "DevicePasswordLessBuildVersion: $($pwdless.DevicePasswordLessBuildVersion)"
# 值=2表示启用"仅允许Windows Hello登录"，会阻止空密码

# 4. 扫描计划任务（查找可疑任务）
Write-Output "=== SCHEDULED TASKS ==="
schtasks /query /fo CSV /v | Select-String -Pattern 'sandbox|codex|password|vnc' -SimpleMatch

# 5. 扫描本地脚本（查找账户修改指令）
Write-Output "=== SCRIPT AUDIT ==="
$paths = @('C:\Users\Administrator', 'D:\Users\Administrator', 'C:\temp', 'F:\')
foreach ($path in $paths) {
    if (Test-Path $path) {
        Get-ChildItem -Path $path -Recurse -Include '*.ps1','*.bat','*.cmd','*.js','*.py' -ErrorAction SilentlyContinue |
            Select-String -Pattern 'net user','password','vnc','sandbox','CodexSandbox' -SimpleMatch |
            ForEach-Object { Write-Output "$($_.Path):$($_.LineNumber): $($_.Line.Trim())" }
    }
}

# 6. 检查Claude Code配置（sandbox设置）
Write-Output "=== CLAUDE CODE SETTINGS ==="
$settingsPath = 'C:\Users\Administrator\.claude\settings.json'
if (Test-Path $settingsPath) {
    $settings = Get-Content $settingsPath -Raw | ConvertFrom-Json
    # 检查是否有sandbox相关配置
    $jsonStr = $settings | ConvertTo-Json -Depth 10
    if ($jsonStr -match 'sandbox|use_sandbox|CodexSandbox') {
        Write-Output "WARNING: Sandbox config found in Claude Code settings!"
        Write-Output $jsonStr
    } else {
        Write-Output "No sandbox config in Claude Code settings (OK)"
    }
} else {
    Write-Output "Claude Code settings.json not found"
}

$localSettingsPath = 'C:\Users\Administrator\.claude\settings.local.json'
if (Test-Path $localSettingsPath) {
    Write-Output "=== CLAUDE CODE LOCAL SETTINGS ==="
    $localSettings = Get-Content $localSettingsPath -Raw | ConvertFrom-Json
    $localJson = $localSettings | ConvertTo-Json -Depth 10
    if ($localJson -match 'sandbox|use_sandbox|CodexSandbox') {
        Write-Output "WARNING: Sandbox config found in local settings!"
    } else {
        Write-Output "No sandbox config in local settings (OK)"
    }
}

# 7. 检查UltraVNC（密码加固策略诱因）
Write-Output "=== VNC SOFTWARE ==="
$uvncDir = 'C:\Program Files\uvnc bvba\UltraVNC'
if (Test-Path $uvncDir) {
    Write-Output "UltraVNC FOUND at: $uvncDir"
    Get-ChildItem $uvncDir | Format-Table Name, Length
} else {
    Write-Output "UltraVNC NOT FOUND (OK)"
}

$uvncReg = Test-Path 'HKLM:\SOFTWARE\uvnc bvba'
Write-Output "UltraVNC Registry: $uvncReg"
```

### 第三阶段：验收

```powershell
# audit_phase3_verify.ps1

# 1. 确认Administrator状态
Write-Output "=== FINAL VERIFICATION ==="
$admin = Get-LocalUser -Name Administrator
Write-Output "Account active: $($admin.Enabled)"          # 必须 Yes
Write-Output "Password required: $($admin.PasswordRequired)"  # 必须 No
Write-Output "Password never expires: $($admin.PasswordNeverExpires)"  # 必须 True

# 2. 确认无幽灵账户
Write-Output "=== ALL USERS (should be standard only) ==="
Get-LocalUser | Format-Table Name, Enabled
# 标准账户: Administrator, Guest(Disabled), DefaultAccount(Disabled), WDAGUtilityAccount(Disabled)

# 3. 确认无新临时账户（对比前后）
Write-Output "=== USER COUNT ==="
$users = Get-LocalUser | Where-Object { $_.Enabled -eq $true }
Write-Output "Enabled users count: $($users.Count)"
# 应为1（仅Administrator）
```

## 执行方式

```bash
# 1. 写PS1脚本到本地
cat > /tmp/audit_phase1.ps1 << 'EOF'
... (上面的脚本内容)
EOF

# 2. SCP到Windows
scp /tmp/audit_phase1.ps1 Administrator@192.168.0.107:C:/Users/Administrator/audit_phase1.ps1

# 3. 远程执行
ssh Administrator@192.168.0.107 'powershell -ExecutionPolicy Bypass -File C:\Users\Administrator\audit_phase1.ps1'

# 4. 清理脚本文件
ssh Administrator@192.168.0.107 'del C:\Users\Administrator\audit_phase1.ps1'
```

## 关键发现

### CodexSandbox账户来源

CodexSandboxOffline/Online 是 Claude Code 内部沙盒机制创建的账户。Claude Code 的 settings.json 和 settings.local.json 中没有 `use_sandbox` 开关——这是硬编码行为，不是用户可配置的。清理方式只有删除账户，无法从配置层面阻止创建。

可能的触发条件：
- Claude Code 执行需要沙盒隔离的任务时自动创建
- 异常退出时未清理临时账户

### UltraVNC密码策略冲突

UltraVNC 预配置策略禁止空密码 Administrator 贌户，可能触发 Windows 本地安全策略加固（强制设密码、禁用空密码登录）。卸载 UltraVNC 后此策略不再生效。

### Program Files 残留清理

SSH下无法删除 Program Files 中的文件（需要 UAC 交互确认）。残留的 unins000.exe 需在 RDP/VNC 桌面手动删除整个 `uvnc bvba` 目录。

## 防御措施

1. **注册表加固**：设置 `DevicePasswordLessBuildVersion=0`（允许空密码）
2. **定期审计**：cronjob 每周检查 `net user` 输出，发现非标准账户立即报警
3. **Claude Code 使用后检查**：每次运行 Claude Code 后检查是否有新账户创建
4. **UltraVNC 已卸载**：不再触发密码加固策略