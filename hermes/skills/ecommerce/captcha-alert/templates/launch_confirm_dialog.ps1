# launch_confirm_dialog.ps1 - WMI启动确认弹窗的启动器
# 用法: powershell -File launch_confirm_dialog.ps1 -ShopKey shop_03
param(
    [string]$ShopKey = "未知店铺"
)

$cmd = 'cmd.exe /c start powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Users\Administrator\login_confirm_dialog.ps1" -ShopKey "' + $ShopKey + '"'
$proc = Invoke-WmiMethod -Class Win32_Process -Name Create -ArgumentList $cmd
Write-Host "Dialog process created, ReturnCode: $($proc.ReturnValue), PID: $($proc.ProcessId)"
