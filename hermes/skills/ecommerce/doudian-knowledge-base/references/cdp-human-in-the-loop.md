# CDP人类协作爬取 — 代码模板

## 场景
抖店学习中心有滑块/点选验证码，AI无法自动过。需要：浏览器置顶 + 蜂鸣提示主人 → 主人手动过 → 继续自动爬。

## 核心代码片段

### PowerShell蜂鸣 + 窗口置顶
```python
def beep():
    """Windows蜂鸣（通过PowerShell Console.Beep）"""
    subprocess.Popen(
        ["powershell", "-Command",
         "[Console]::Beep(800,300); Start-Sleep -Milliseconds 200; "
         "[Console]::Beep(1000,300); Start-Sleep -Milliseconds 200; "
         "[Console]::Beep(1200,500)"],
        creationflags=0x00000010
    )

def bring_to_front():
    """把Edge窗口置顶（Win32 API）"""
    subprocess.Popen(
        ["powershell", "-Command",
         "Add-Type @'\\n"
         "using System;\\n"
         "using System.Runtime.InteropServices;\\n"
         "public class Win {\\n"
         "  [DllImport(\"user32.dll\")] public static extern bool SetForegroundWindow(IntPtr hWnd);\\n"
         "  [DllImport(\"user32.dll\")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);\\n"
         "}\\n"
         "'@\\n"
         "$proc = Get-Process msedge -ErrorAction SilentlyContinue | Select -First 1\\n"
         "if ($proc) { [Win]::ShowWindow($proc.MainWindowHandle, 9); [Win]::SetForegroundWindow($proc.MainWindowHandle) }"],
        creationflags=0x00000010
    )
```

### Python自己的文件日志（解决SSH重定向缓冲）
```python
import sys, io, builtins

class LogCapture:
    def __init__(self, path):
        self.file = open(path, 'w', encoding='utf-8', buffering=1)  # 行缓冲
    def write(self, msg):
        if msg.strip():
            self.file.write(msg)
            self.file.flush()
    def flush(self):
        self.file.flush()

_log_out = LogCapture(LOG_FILE)
def print(*args, **kwargs):
    kwargs.pop('flush', None)  # 避免与builtins.print的flush冲突
    msg = ' '.join(str(a) for a in args) + '\n'
    _log_out.write(msg)
    builtins.print(*args, flush=True, **kwargs)
```

### wait_for_human — 检测验证码并等待
```python
async def wait_for_human(page, label=""):
    """等待主人手动处理验证码/登录"""
    print(f"\n>>> NEED HUMAN: {label} <<<")
    beep()
    bring_to_front()

    for i in range(600):  # 最多等10分钟
        url = page.url
        if "login" not in url.lower():
            # 检查验证码是否消失
            has_captcha = await page.evaluate("""() => {
                const dc = document.querySelector('[class*="DragController"]');
                const cc = document.querySelector('#captcha_container');
                return (dc && dc.offsetParent !== null) || (cc && cc.offsetParent !== null);
            }""")
            if not has_captcha:
                print(f"  Human done! ({i}s)")
                return True

        if i > 0 and i % 15 == 0:
            beep()
            bring_to_front()
            print(f"  Waiting... {i}s")

        await page.wait_for_timeout(1000)

    print("  Timeout!")
    return False
```

### CDP连接3号Edge
```python
from playwright.async_api import async_playwright

CDP_PORT = 9224  # doudian_manager.py开的CDP端口

pw = await async_playwright().start()
browser = await pw.chromium.connect_over_cdp(f"http://127.0.0.1:{CDP_PORT}")
ctx = browser.contexts[0]  # 复用已有context（含登录cookie）

# 加载额外cookie（爬虫cookie文件）
cookies = load_cookies()
await ctx.add_cookies([{
    "name": c["name"], "value": c["value"],
    "domain": c.get("domain", ""), "path": c.get("path", "/"),
    "expires": c.get("expires", -1),
    "httpOnly": c.get("httpOnly", False),
    "secure": c.get("secure", False),
    "sameSite": c.get("sameSite", "Lax"),
} for c in cookies])

page = ctx.pages[0] if ctx.pages else await ctx.new_page()
```

### 登录检测和Cookie保存
```python
await page.goto(BASE_URL, wait_until='domcontentloaded', timeout=30000)
await page.wait_for_timeout(3000)

if "login" in page.url.lower():
    print(">>> Cookie expired, need login! <<<")
    await wait_for_human(page, "LOGIN - Please login in browser window")
    new_cookies = await ctx.cookies()
    save_cookies(new_cookies)  # 立即保存新Cookie
    print("New cookies saved")
```

## 已知问题

1. **Session 0浏览器窗口不可见** — 3号Edge在Services会话运行，RDP进去的用户在Session 1。CDP可用但窗口对RDP用户隐藏。主人需RDP进3号才能看到浏览器实际状态。

2. **pythonw启动时工作目录** — `start /b pythonw.exe -u script.py` 的工作目录是 `%USERPROFILE%`，不是脚本所在目录。脚本内用绝对路径。

3. **curl检测CDP** — `curl -s http://127.0.0.1:9224/json` 返回webSocketDebuggerUrl列表即正常。

4. **`start /b` / `Start-Process -WindowStyle Hidden` + Python文件I/O静默失败** — 通过SSH用`start /b python.exe`或`Start-Process -WindowStyle Hidden python.exe`启动的进程，Python的`open()`写日志文件会静默失败（进程在跑但日志文件不存在或为空）。**唯一可靠方式：SSH前台执行** `ssh 3号 'cd /d C:\tmp && C:\Python311\python.exe -u script.py'`（用terminal background=true后台化）。不要用`start /b`或`Start-Process`。

5. **CDP Playwright page操作可能永久挂起** — `page.goto()`、`page.evaluate()`在CDP连接的浏览器上可能永远不返回（尤其是页面有弹窗/对话框时）。**必须用`asyncio.wait_for(timeout=...)`包裹所有page操作**，超时后用`await page.goto("about:blank")`恢复page状态再继续。

6. **`launch_persistent_context`复用shop_02 User Data会锁冲突** — doudian_manager.py的Edge已占用shop_02的User Data目录，`launch_persistent_context(user_data_dir=SHOP02_USER_DATA)`会失败。**正确做法：CDP `connect_over_cdp`连接已有Edge，或用独立User Data目录+Cookie注入**。

7. **Windows文件名`[Errno 22] Invalid argument`** — 中文标题含冒号、问号等Windows禁止字符时`open()`报错。`safe_fn()`必须：剥离`\x00-\x1f\x7f`控制字符、处理Windows保留名(CON/PRN/AUX等)、不以点结尾、fallback用article_id作文件名。

## 健壮爬虫代码模板

### safe_fn — Windows安全文件名
```python
def safe_fn(title):
    if not title:
        return 'untitled'
    s = re.sub(r'[\\/:*?"<>|\x00-\x1f\x7f\n\r\t]', '_', title)
    s = re.sub(r'_+', '_', s).strip('_ ')
    reserved = {'CON','PRN','AUX','NUL','COM1','COM2','COM3','COM4','COM5','COM6','COM7','COM8','COM9','LPT1','LPT2','LPT3','LPT4','LPT5','LPT6','LPT7','LPT8','LPT9'}
    if s.upper() in reserved:
        s = s + '_doc'
    s = s.rstrip('.')
    return s[:80] if s else 'untitled'
```

### safe_goto — 带超时保护的page导航
```python
async def safe_goto(page, url, timeout=15000):
    try:
        resp = await asyncio.wait_for(
            page.goto(url, wait_until='domcontentloaded', timeout=timeout),
            timeout=timeout/1000 + 5
        )
        return resp
    except asyncio.TimeoutError:
        print(" TIMEOUT", end='')
        return None
    except Exception as e:
        print(f" ERR({str(e)[:40]})", end='')
        return None
```

### 文章爬取循环 — 超时+恢复
```python
for a in articles:
    try:
        saved = await asyncio.wait_for(
            crawler.crawl_article(aid, title, section),
            timeout=30000
        )
    except asyncio.TimeoutError:
        print(" ART_TIMEOUT", end='')
        crawler.fail_count += 1
        # 恢复page状态
        try:
            await asyncio.wait_for(page.goto("about:blank", timeout=5000), timeout=8)
        except:
            pass
    except Exception as e:
        print(f" ART_ERR({str(e)[:40]})", end='')
        crawler.fail_count += 1
        try:
            await asyncio.wait_for(page.goto("about:blank", timeout=5000), timeout=8)
        except:
            pass
```

### 文件写入 — OSError fallback
```python
try:
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(content)
except OSError:
    # 文件名仍有问题，用article_id
    out_path = out_dir / f"{article_id}.md"
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(content)
```
