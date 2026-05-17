# launch_login_alarm.ps1 - WMI启动报警进程的启动器
# 用法: powershell -File launch_login_alarm.ps1 -ShopKey shop_03
param(
    [string]$ShopKey = "未知店铺"
)

$cmd = 'cmd.exe /c start /min powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Users\Administrator\start_login_alarm.ps1" -ShopKey "' + $ShopKey + '"'
$proc = Invoke-WmiMethod -Class Win32_Process -Name Create -ArgumentList $cmd
Write-Host "Alarm process created, ReturnCode: $($proc.ReturnValue), PID: $($proc.ProcessId)"

Start-Sleep -Seconds 4
$alarmPid = Get-Content "C:\Users\Administrator\login_alarm_pid.txt" -ErrorAction SilentlyContinue
Write-Host "Alarm PID from file: $alarmPid"
