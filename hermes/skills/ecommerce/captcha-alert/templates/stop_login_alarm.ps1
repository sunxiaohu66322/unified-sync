# stop_login_alarm.ps1 - 停止登录报警音乐
# 用法: powershell -File stop_login_alarm.ps1

$pidFile = "C:\Users\Administrator\login_alarm_pid.txt"
$alarmPid = Get-Content $pidFile -ErrorAction SilentlyContinue

if ($alarmPid) {
    $proc = Get-Process -Id $alarmPid -ErrorAction SilentlyContinue
    if ($proc) {
        Stop-Process -Id $alarmPid -Force
        Write-Host "Alarm process $alarmPid killed"
    } else {
        Write-Host "Alarm process $alarmPid not found (already stopped)"
    }
    Remove-Item $pidFile -ErrorAction SilentlyContinue
} else {
    Write-Host "No alarm PID file found"
}

# 兜底：杀所有匹配的报警进程
Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" | Where-Object { $_.CommandLine -like '*start_login_alarm*' } | ForEach-Object {
    Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
    Write-Host "Also killed orphan alarm process $($_.ProcessId)"
}
