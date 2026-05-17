#!/usr/bin/env python3
"""
从Windows 3号节点拉取图片到本地，返回本地路径 v4

安全设计（经DeepSeek四轮审查）：
- 所有SCP命令使用-T选项禁用远程shell扩展
- 所有SCP命令添加--分隔符，防止选项混淆
- 临时文件名使用UUID，不含用户控制字符
- 远程路径含shell元字符时跳过直接SCP，走PowerShell安全通道
- PowerShell路径通过Base64+单引号传递，防命令注入
- 路径消毒：拒绝shell元字符、以-开头的basename
"""
import sys
import os
import subprocess
import base64
import uuid
import re

WIN_HOST = "Administrator@192.168.0.107"
SSH_KEY = os.path.expanduser("~/.ssh/id_ed25519_simon")
LOCAL_DIR = "/tmp/hermes_vision"

# Shell元字符黑名单
SHELL_META_CHARS = set('`$|&;<>(){}!#~\n\r')


def _validate_path_for_scp(path: str) -> bool:
    """校验路径是否安全用于SCP"""
    if any(c in path for c in SHELL_META_CHARS):
        return False
    # 拒绝以-开头的basename，防止被SCP解释为选项
    basename = path.replace('\\', '/').split('/')[-1]
    if basename.startswith('-'):
        return False
    return True


def _ssh_run(cmd_parts, timeout=30):
    """安全执行SSH命令，使用列表形式避免本地shell注入"""
    return subprocess.run(
        ["ssh", "-i", SSH_KEY, WIN_HOST] + cmd_parts,
        capture_output=True, text=True, timeout=timeout
    )


def _get_short_path(win_path: str) -> str:
    """在Windows端获取8.3短路径，解决中文路径问题"""
    src_b64 = base64.b64encode(win_path.encode('utf-8')).decode('ascii')
    ps_cmd = (
        f'powershell -Command "'
        f'$p=[System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String(\'{src_b64}\'));'
        f'(New-Object -ComObject Scripting.FileSystemObject).GetFile($p).ShortPath"'
    )
    result = _ssh_run([ps_cmd], timeout=15)
    if result.returncode == 0 and result.stdout.strip():
        return result.stdout.strip()
    return win_path


def _pull_via_powershell(win_path: str, local_path: str) -> str:
    """通过PowerShell安全复制文件（路径通过Base64编码传递）"""
    tmp_win = f"C:\\Users\\Administrator\\hermes_tmp_{uuid.uuid4().hex}.dat"
    src_b64 = base64.b64encode(win_path.encode('utf-8')).decode('ascii')
    dst_b64 = base64.b64encode(tmp_win.encode('utf-8')).decode('ascii')
    ps_copy = (
        f'powershell -Command "'
        f'$src=[System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String(\'{src_b64}\'));'
        f'$dst=[System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String(\'{dst_b64}\'));'
        f'Copy-Item -LiteralPath $src -Destination $dst -Force"'
    )
    _ssh_run([ps_copy], timeout=15)
    
    # SCP拉取临时文件（文件名是UUID，安全）
    subprocess.run(
        ["scp", "-T", "-i", SSH_KEY, "--", f"{WIN_HOST}:{tmp_win}", local_path],
        capture_output=True, text=True, timeout=30
    )
    
    # 安全清理临时文件
    del_b64 = base64.b64encode(tmp_win.encode('utf-8')).decode('ascii')
    ps_del = (
        f'powershell -Command "'
        f'$f=[System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String(\'{del_b64}\'));'
        f'Remove-Item -LiteralPath $f -Force -ErrorAction SilentlyContinue"'
    )
    _ssh_run([ps_del], timeout=10)
    
    return local_path if os.path.exists(local_path) and os.path.getsize(local_path) > 0 else ""


def pull_image(win_path: str) -> str:
    """从Windows节点拉取图片，返回Linux本地路径"""
    os.makedirs(LOCAL_DIR, exist_ok=True, mode=0o700)
    local_path = os.path.join(LOCAL_DIR, f"{uuid.uuid4().hex}.dat")
    
    # 方案A: 直接SCP（路径安全时）
    if _validate_path_for_scp(win_path):
        result = subprocess.run(
            ["scp", "-T", "-i", SSH_KEY, "--", f"{WIN_HOST}:{win_path}", local_path],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode == 0 and os.path.exists(local_path) and os.path.getsize(local_path) > 0:
            return local_path
    
    # 方案B: 获取短路径后SCP（中文路径）
    if _validate_path_for_scp(win_path):
        short_path = _get_short_path(win_path)
        if short_path != win_path:
            result = subprocess.run(
                ["scp", "-T", "-i", SSH_KEY, "--", f"{WIN_HOST}:{short_path}", local_path],
                capture_output=True, text=True, timeout=30
            )
            if result.returncode == 0 and os.path.exists(local_path) and os.path.getsize(local_path) > 0:
                return local_path
    
    # 方案C: PowerShell安全通道（处理所有复杂路径）
    return _pull_via_powershell(win_path, local_path)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python windows_screenshot_pull.py <windows_path>", file=sys.stderr)
        sys.exit(1)
    path = pull_image(sys.argv[1])
    print(path)
