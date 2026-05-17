# login_confirm_dialog.ps1 - 登录确认弹窗（阻塞式）
# 点确认后自动停止报警音乐
# 用法: powershell -File login_confirm_dialog.ps1 [-ShopKey "shop_03"]

param(
    [string]$ShopKey = "未知店铺"
)

Add-Type -AssemblyName PresentationFramework
$msg = @"
店铺 [$ShopKey] 登录失败，需要人工处理！

1. 请通过VNC远程登录
2. 登录完成后点击「确定」停止报警

报警音乐将持续播放直到确认！
"@
$result = [System.Windows.MessageBox]::Show($msg, "⚠ 登录失败报警", "OK", "Warning")

# 确认后停止报警
powershell -File "C:\Users\Administrator\stop_login_alarm.ps1"
Write-Host "Dialog confirmed, alarm stopped"
