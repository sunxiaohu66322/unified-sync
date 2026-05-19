#!/usr/bin/env python3
"""
跨平台登录/验证码提醒工具
- 声音警报：限时45秒自动停止，Windows用winsound，Linux/macOS用系统命令
- 弹窗提醒：置顶显示，Windows用tkinter，Linux用zenity/notify-send，macOS用osascript
- 无GUI环境：终端闪烁+文字提醒
"""

import sys
import os
import threading
import time
import platform
import subprocess

if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

_sound_playing = False
SOUND_DURATION = 45  # 声音最长播放秒数


def _play_sound_windows():
    """Windows: winsound.Beep循环，限时45秒"""
    global _sound_playing
    try:
        import winsound
        start = time.time()
        while _sound_playing and (time.time() - start) < SOUND_DURATION:
            winsound.Beep(1500, 300)
            winsound.Beep(2000, 300)
            winsound.Beep(2500, 300)
    except Exception:
        # winsound不可用，终端响铃
        start = time.time()
        while _sound_playing and (time.time() - start) < SOUND_DURATION:
            sys.stdout.write('\a')
            sys.stdout.flush()
            time.sleep(1)


def _play_sound_linux():
    """Linux/macOS: 系统命令播放，限时45秒"""
    global _sound_playing
    system = platform.system()
    start = time.time()

    while _sound_playing and (time.time() - start) < SOUND_DURATION:
        if system == 'Darwin':
            try:
                subprocess.run(['say', '需要人工操作'], capture_output=True, timeout=3)
            except Exception:
                try:
                    subprocess.run(['afplay', '/System/Library/Sounds/Sosumi.aiff'],
                                   capture_output=True, timeout=3)
                except Exception:
                    sys.stdout.write('\a')
                    sys.stdout.flush()
        else:
            played = False
            for cmd in [
                ['paplay', '/usr/share/sounds/freedesktop/stereo/bell.oga'],
                ['aplay', '-q', '/usr/share/sounds/alsa/Front_Center.wav'],
                ['beep', '-f', '1500', '-l', '300', '-r', '3'],
            ]:
                try:
                    subprocess.run(cmd, capture_output=True, timeout=3)
                    played = True
                    break
                except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
                    continue
            if not played:
                sys.stdout.write('\a')
                sys.stdout.flush()
        time.sleep(1.5)


def _popup_windows(title, message):
    """Windows: tkinter弹窗，置顶"""
    try:
        import tkinter as tk
        root = tk.Tk()
        root.title(title)
        root.geometry("440x240")
        root.configure(bg='#cc0000')
        root.attributes('-topmost', True)
        # 再次确保置顶
        root.after(100, lambda: root.attributes('-topmost', True))
        root.focus_force()

        tk.Label(root, text="⚠ 需要人工操作 ⚠", font=("Arial", 18, "bold"),
                 bg='#cc0000', fg='white').pack(pady=10)
        tk.Label(root, text=message, font=("Arial", 14),
                 bg='#cc0000', fg='white', wraplength=400).pack(pady=10)
        tk.Button(root, text="已处理，继续", font=("Arial", 14),
                  bg='#00aa00', fg='white', command=root.destroy,
                  cursor='hand2', activebackground='#008800').pack(pady=15)
        root.mainloop()
    except Exception:
        # tkinter不可用时，用PowerShell WPF弹窗
        try:
            # 转义PowerShell特殊字符
            safe_title = title.replace('"', "'").replace('$', '`$')
            safe_msg = message.replace('"', "'").replace('$', '`$').replace('\n', "`n")
            ps_script = f'''
Add-Type -AssemblyName PresentationFramework
[System.Windows.MessageBox]::Show("{safe_msg}", "{safe_title}", "OK", "Warning")
'''
            subprocess.run(['powershell', '-Command', ps_script], timeout=60)
        except Exception:
            _terminal_alert(title, message)


def _popup_linux(title, message):
    """Linux: zenity置顶弹窗 + notify-send通知"""
    # 先发桌面通知（不阻塞）
    try:
        subprocess.Popen(['notify-send', '-u', 'critical', '-t', '60000', title, message],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass

    # zenity弹窗（阻塞等待用户确认）
    try:
        subprocess.run(
            ['zenity', '--warning', '--title', title, '--text', message,
             '--width=420', '--ok-label=已处理，继续'],
            timeout=120
        )
        return
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    # kdialog
    try:
        subprocess.run(
            ['kdialog', '--sorry', message, '--title', title,
             '--ok-label', '已处理，继续'],
            timeout=120
        )
        return
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    # xmessage
    try:
        subprocess.run(
            ['xmessage', '-center', '-default', 'OK',
             '-button', '已处理，继续', f'{title}\n\n{message}'],
            timeout=120
        )
        return
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    # 无GUI工具，终端提醒
    _terminal_alert(title, message)


def _popup_macos(title, message):
    """macOS: osascript弹窗，置顶"""
    try:
        safe_msg = message.replace('"', '\\"').replace('\n', '\\n')
        safe_title = title.replace('"', '\\"')
        script = f'''
tell application "System Events"
    display dialog "{safe_msg}" with title "{safe_title}" buttons {{"已处理，继续"}} default button 1 with icon stop
end tell'''
        subprocess.run(['osascript', '-e', script], timeout=120)
    except Exception:
        _terminal_alert(title, message)


def _terminal_alert(title, message):
    """终端文字提醒（无GUI环境fallback）"""
    global _sound_playing
    border = "=" * 50
    print(f"\n\a{border}")
    print(f"  ⚠ {title}")
    print(f"  {message}")
    print(f"{border}")
    print("  等待用户确认... (按Enter继续)")
    try:
        input()
    except EOFError:
        # 非交互环境，等45秒自动继续
        time.sleep(45)


def alert(title="需要人工操作", message="请完成验证/登录后继续", sound=True):
    """
    发出登录/验证码提醒

    Args:
        title: 弹窗标题
        message: 弹窗内容
        sound: 是否播放声音警报（限时45秒自动停止）
    """
    global _sound_playing
    system = platform.system()

    # 启动声音警报线程（限时45秒自动停止）
    if sound:
        _sound_playing = True
        if system == 'Windows':
            t = threading.Thread(target=_play_sound_windows, daemon=True)
        else:
            t = threading.Thread(target=_play_sound_linux, daemon=True)
        t.start()

    # 弹窗提醒（阻塞直到用户确认）
    try:
        if system == 'Windows':
            _popup_windows(title, message)
        elif system == 'Darwin':
            _popup_macos(title, message)
        else:
            _popup_linux(title, message)
    except Exception:
        _terminal_alert(title, message)

    # 停止声音
    _sound_playing = False
    time.sleep(0.3)


# ============ 预设场景 ============

def alert_verify(platform_name=""):
    """验证码提醒"""
    name = f" {platform_name}" if platform_name else ""
    alert(f"{name}验证码警告", f"{name}触发验证码！\n请手动完成验证后点击下方按钮")

def alert_login(platform_name=""):
    """登录提醒"""
    name = f" {platform_name}" if platform_name else ""
    alert(f"{name}需要登录", f"{name}需要登录！\n请在手机/浏览器上登录后点击下方按钮")

def alert_captcha(platform_name=""):
    """图形验证码/滑块验证提醒"""
    name = f" {platform_name}" if platform_name else ""
    alert(f"{name}验证码拦截", f"{name}出现图形验证码/滑块验证！\n请手动完成验证后点击下方按钮")

def alert_qrcode(platform_name=""):
    """扫码登录提醒"""
    name = f" {platform_name}" if platform_name else ""
    alert(f"{name}扫码登录", f"{name}需要扫码登录！\n请用手机扫描二维码后点击下方按钮")

def alert_2fa(platform_name=""):
    """二次验证/短信验证提醒"""
    name = f" {platform_name}" if platform_name else ""
    alert(f"{name}二次验证", f"{name}需要短信/邮箱验证码！\n请输入验证码后点击下方按钮")

def alert_block(platform_name="", reason=""):
    """被封禁/限制提醒"""
    name = f" {platform_name}" if platform_name else ""
    reason_text = f"\n原因: {reason}" if reason else ""
    alert(f"{name}操作被限制", f"{name}操作被限制或封禁！{reason_text}\n请检查后点击下方按钮")


# ============ CLI入口 ============

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="跨平台登录/验证码提醒工具")
    parser.add_argument('--type', choices=['verify', 'login', 'captcha', 'qrcode', '2fa', 'block', 'custom'],
                       default='custom', help='提醒类型')
    parser.add_argument('--title', default='需要人工操作', help='弹窗标题')
    parser.add_argument('--message', default='请完成操作后继续', help='弹窗内容')
    parser.add_argument('--platform', default='', help='平台名称（如"抖音商城"）')
    parser.add_argument('--no-sound', action='store_true', help='不播放声音')
    args = parser.parse_args()

    alert_funcs = {
        'verify': alert_verify,
        'login': alert_login,
        'captcha': alert_captcha,
        'qrcode': alert_qrcode,
        '2fa': alert_2fa,
        'block': alert_block,
    }

    if args.type == 'custom':
        alert(args.title, args.message, sound=not args.no_sound)
    else:
        alert_funcs[args.type](args.platform)