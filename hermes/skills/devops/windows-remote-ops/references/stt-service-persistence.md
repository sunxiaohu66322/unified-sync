# STT 9977 服务持久化与配置修复 (2026-05-09)

## 问题概述

通过SSH远程启动STT服务后，SSH断开时服务随之退出。

## 根因链

1. **SSH后台启动的进程随session消亡**: `cmd /c start /b`, PowerShell `Start-Process`, VBS `Shell.Application.ShellExecute` 全部在SSH断开后被Windows杀死
2. **gevent的serve_forever()读stdin**: start.py第686行 `http_server.serve_forever()` 内部会读 `sys.stdin`。SSH非交互session中stdin立即关闭，导致gevent退出
3. **pythonw.exe 无控制台**: 启动pythonw时stdin可能为None或isatty()返回False，但start.py没有任何stdin重定向代码

## 修复方案

### 方案1: Task Scheduler (已验证成功)

```bash
# 创建计划任务，开机自启，/IT标志确保交互式Session
ssh ... "schtasks /Create /TN STT_Service /TR '\"C:\\Python311\\python.exe\" \"C:\\Users\\Administrator\\stt_wrapper.py\"' /SC ONLOGON /RU Administrator /RL HIGHEST /F"

# 立即运行
ssh ... "schtasks /Run /TN STT_Service"

# 验证端口
sleep 15 && ssh ... "netstat -ano | findstr 9977"
```

### 方案2: stdin重定向 + wrapper脚本 (已在start.py中实施)

start.py开头添加:
```python
import sys, os

# Fix stdin for pythonw / non-interactive SSH sessions
try:
    if sys.stdin is None:
        sys.stdin = os.fdopen(os.open(os.devnull, os.O_RDWR), 'r')
    elif not sys.stdin.isatty():
        sys.stdin = os.fdopen(os.open(os.devnull, os.O_RDWR), 'r')
except Exception:
    sys.stdin = os.fdopen(os.open(os.devnull, os.O_RDWR), 'r')
```

wrapper脚本 (stt_wrapper.py) 保持stdin=PIPE打开:
```python
proc = subprocess.Popen(
    [PYTHON, START_PY],
    stdin=subprocess.PIPE,  # Keep stdin open
    stdout=log,
    stderr=log,
    cwd=STT_DIR
)
```

## 关键发现: set.ini 覆盖 cfg.py

**症状**: cfg.py 第17行 `web_address` 已改为 `0.0.0.0:9977`，但服务始终绑定 `127.0.0.1:9977`

**根因**: start.py 的 `parse_ini()` 从 `set.ini` 读取配置，`set.ini` 中的 `web_address=127.0.0.1:9977` 覆盖了 cfg.py 的默认值

**修复**: 必须修改 `F:\stt-20250805\set.ini`:
```python
ssh ... "python -c \"c=open('F:/stt-20250805/set.ini','r',encoding='utf-8').read(); c=c.replace('web_address=127.0.0.1:9977','web_address=0.0.0.0:9977'); open('F:/stt-20250805/set.ini','w',encoding='utf-8').write(c)\""
```

## 关键发现: cfg.py 被PowerShell损坏

**症状**: `SyntaxError: unterminated string literal (detected at line 27)` — `initial_prompt_zh` 的值在中间被截断

**根因**: 之前用PowerShell `Set-Content` 或重定向修改 cfg.py 时，中文字符编码被破坏

**修复**: 从Linux备份恢复 + Python修改:
```bash
# 1. 从Linux备份恢复
scp /mnt/hdd/projects/stt/stslib/cfg.py Administrator@192.168.0.107:F:/stt-20250805/stslib/cfg.py

# 2. 用Python修改（永远不用PowerShell写含中文的配置文件）
ssh ... "python -c \"c=open('F:/stt-20250805/stslib/cfg.py','r',encoding='utf-8').read(); c=c.replace('from opencc import OpenCC','try:\\n    from opencc import OpenCC\\nexcept ImportError:\\n    OpenCC = None'); open('F:/stt-20250805/stslib/cfg.py','w',encoding='utf-8').write(c)\""
```

## opencc 必须可选

cfg.py 第7行 `from opencc import OpenCC` 在Windows上会失败（未安装opencc包）。必须用try/except包裹。同时 `cc = OpenCC(trans)` 也需要保护:
```python
# opencc optional import
try:
    from opencc import OpenCC
except ImportError:
    OpenCC = None

# usage
cc = OpenCC(trans) if OpenCC else None
```

## 验证命令

```bash
# 检查端口绑定（应该是 0.0.0.0:9977，不是 127.0.0.1:9977）
ssh ... "netstat -ano | findstr 9977"
# 期望: TCP    0.0.0.0:9977           0.0.0.0:0              LISTENING

# 外部访问测试
curl -s -o /dev/null -w "%{http_code} %{size_download}" http://192.168.0.107:9977/

# 检查计划任务
ssh ... "schtasks /Query /TN STT_Service /FO LIST"

# 检查wrapper日志
ssh ... "type C:\\Users\\Administrator\\stt_wrapper.log"
```

## 保存目录持久化 (2026-05-10)

**问题**: 前端设置了保存目录后，F5刷新页面就丢失。

**根因**: 保存目录值只存在JS变量中，页面刷新后内存清空。

**修复**: 用 `localStorage('stt_save_dir')` 持久化，页面加载时恢复值，process请求自动带save_dir参数。

```javascript
// 页面加载时恢复
var saveDirInput = document.getElementById('save-dir');
var saved = localStorage.getItem('stt_save_dir');
if (saved) saveDirInput.value = saved;

// 值变化时保存
saveDirInput.addEventListener('change', function() {
    localStorage.setItem('stt_save_dir', this.value.trim());
});

// process请求时带入
var field = Object.assign({}, CFG, {wav_name: file.data});
var saveDir = saveDirInput.value.trim();
if (saveDir) field.save_dir = saveDir;
```

## schtasks 方案确认 (2026-05-10)

**实测结论**: schtasks是唯一可靠的SSH远程持久化方案。

- `cmd /c start /b pythonw.exe` → 进程随SSH退出
- `cmd /c start /b python.exe < NUL` → 进程随SSH退出
- `PowerShell Start-Process -WindowStyle Hidden` → 进程随SSH退出
- `schtasks /Create /Run` → **进程独立于SSH会话，SSH断开后仍运行**

schtasks进程的父进程是Task Scheduler服务(winmgmt)，不是SSH的cmd.exe，所以SSH断开时不会被杀。
