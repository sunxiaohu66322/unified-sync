# start_login_alarm.ps1 - 启动渐进音量报警（独立进程，不停直到被杀）
# 用法: powershell -File start_login_alarm.ps1 [-ShopKey "shop_03"]
# 报警进程PID写入 C:\Users\Administrator\login_alarm_pid.txt

param(
    [string]$ShopKey = "未知店铺",
    [string]$WavFile = "C:\WINDOWS\Media\Alarm01.wav",
    [string]$PidFile = "C:\Users\Administrator\login_alarm_pid.txt"
)

# 把当前进程PID写入文件
$PID | Out-File -FilePath $PidFile -Encoding UTF8 -Force

Add-Type -AssemblyName presentationCore
$player = New-Object System.Windows.Media.MediaPlayer
$player.Open($WavFile)
Start-Sleep -Milliseconds 800

$volume = 0.1
$player.Volume = $volume

while ($true) {
    $player.Position = [TimeSpan]::Zero
    $player.Play()
    Start-Sleep -Seconds 2

    if ($volume -lt 1.0) {
        $volume = [Math]::Min(1.0, $volume + 0.1)
        $player.Volume = $volume
    }

    Start-Sleep -Milliseconds 500
}
