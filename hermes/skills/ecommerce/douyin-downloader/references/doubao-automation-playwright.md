# 豆包自动化 — Playwright独立实例方案（v5, 2026-05-11）

## 背景：CDP方案为何放弃

CDP直连方案（连接 `127.0.0.1:9222`）在以下条件下不可用：
- 用户的Chrome正在运行（56个进程）
- 新启动的Chrome实例会作为窗口加入已有Chrome进程，**忽略** `--remote-debugging-port` 参数
- 杀用户Chrome重启会丢失登录态且影响用户工作

**解决方案**：Playwright launch 独立Chromium实例 + Cookie注入

---

## 架构

```
Playwright(独立Chromium) ← Cookie注入 ← doubao_cookies.json
       ↓
  豆包网页聊天页
       ↓
  textarea输入 + Enter发送
       ↓
  轮询.flow-markdown-body 稳定检测
       ↓
  DOM提取文本 → Set-Clipboard
```

---

## 脚本位置

- 主脚本：`D:\SimonApp\douyin-downloader\doubao_lite.py`（v2，Playwright独立Chromium+Cookie注入，**2026-05-12验证可用**）
- 辅助脚本：`D:\SimonApp\douyin-downloader\ask_doubao.py`（封装doubao_lite.py，接受URL参数）
- Cookie文件：`D:\SimonApp\douyin-downloader\doubao_cookies.json`（27条Cookie，2026-05-12验证有效）
- 登录工具：`C:\Users\Administrator\doubao_login.bat`（bat包装，解决路径空格问题）
- schtasks包装：`C:\Users\Administrator\doubao_login_run.bat`
- Profile目录：`D:\SimonApp\douyin-downloader\doubao_pw_profile\`（Playwright持久化上下文）

> ⚠️ 旧路径 `C:\Users\Administrator\doubao_lite.py` 已废弃，当前版本在 `D:\SimonApp\douyin-downloader\` 下

---

## v3设计原则（重要！）

**用户明确要求：机械式操作，少判断，固定步骤。**

这些操作（打开页面、粘贴问题、等待、按按钮、复制到剪贴板）都是固定的机械动作，不需要复杂的条件判断逻辑。直接写死步骤即可。

v2的问题：
1. Cookie保存只过滤domain含'doubao'的，漏掉关键Cookie → v3保存所有Cookie
2. check_login判断过于复杂 → v3简化为：有登录按钮=未登录，有textarea=已登录
3. login流程没有提示音和窗口置顶 → v3加入play_alert + bring_window_to_front
4. 整体代码判断太多 → v3机械式，步骤写死

---

## 半自动化工作流（关键！）

**用户要求**：AI负责弹出窗口+提示音+置顶 → 主人听到提示音去桌面操作 → 后续AI自动完成。

**不是**：AI发消息告诉主人去操作。

完整流程：
1. AI通过schtasks在Windows Session 1启动 `doubao_lite.py login`
2. 脚本自动播放提示音（Alarm05.wav）
3. 脚本自动把Chromium窗口置顶（Win32 SetForegroundWindow）
4. 主人听到提示音，看到窗口，扫码登录
5. 脚本检测到登录成功，自动保存Cookie（存两次，防延迟Cookie丢失）
6. 后续ask操作AI自动完成

---

## 核心代码片段（v3）

### 浏览器启动 + Cookie注入

```python
from playwright.sync_api import sync_playwright

browser = p.chromium.launch(
    headless=False,
    args=['--disable-notifications', '--disable-infobars', '--disable-features=TranslateUI']
)
context = browser.new_context()
if cookies:
    inject_cookies(context, cookies)
```

### Cookie注入（不过滤domain）

```python
def inject_cookies(context, cookies):
    pw_cookies = []
    for c in cookies:
        pw_c = {
            'name': c['name'],
            'value': c['value'],
            'domain': c['domain'],
            'path': c.get('path', '/'),
        }
        if c.get('expires', -1) > 0:
            pw_c['expires'] = c['expires']
        if c.get('httpOnly'):
            pw_c['httpOnly'] = True
        if c.get('secure'):
            pw_c['secure'] = True
        if c.get('sameSite') and c['sameSite'] != 'None':
            pw_c['sameSite'] = c['sameSite']
        pw_cookies.append(pw_c)
    context.add_cookies(pw_cookies)
```

### Cookie保存（v3关键修复！）

```python
def save_all_cookies(context):
    """保存context的所有Cookie，不过滤domain"""
    cookies = context.cookies()
    with open(COOKIE_FILE, 'w', encoding='utf-8') as f:
        json.dump(cookies, f, ensure_ascii=False, indent=2)
    return len(cookies)
```

**v2的bug**：`save_cookies` 只保存 `domain` 含 'doubao' 的Cookie，漏掉了关键Cookie（如sessionid可能domain是`.bytedance.com`等）。v3保存所有Cookie。

### 登录检测（v3简化版）

```python
def is_logged_in(page):
    """简单判断：页面有textarea且没有登录按钮"""
    result = page.evaluate("""() => {
        const btns = document.querySelectorAll('button');
        for (const b of btns) {
            const t = b.innerText.trim();
            if (t === '登录' || t === 'Log in' || t === 'Login') return false;
        }
        return !!document.querySelector('textarea');
    }""")
    return result
```

### 提示音 + 窗口置顶

```python
def play_alert():
    """播放提示音（异步，不阻塞）"""
    subprocess.Popen(
        ['powershell', '-Command',
         "(New-Object System.Media.SoundPlayer 'C:\\Windows\\Media\\Alarm05.wav').PlaySync()"],
        creationflags=0x00000008  # DETACHED_PROCESS
    )

def bring_window_to_front():
    """把Chromium窗口置顶"""
    # 用Win32 API: ShowWindow(SW_RESTORE=9) + SetForegroundWindow
    ...
```

### 发送消息（机械式）

```python
# 1. 点击输入框
ta = page.query_selector('textarea')
ta.click()
time.sleep(0.3)

# 2. 输入文字
page.keyboard.type(prompt, delay=20)
time.sleep(0.3)

# 3. 按Enter发送
page.keyboard.press('Enter')
```

### 等待回复（机械式）

```python
time.sleep(3)
last_len = 0
stable_count = 0

while time.time() - start < max_wait:
    info = page.evaluate("""() => {
        const bodies = document.querySelectorAll('.flow-markdown-body');
        if (!bodies.length) return {len: 0, generating: true};
        const last = bodies[bodies.length - 1];
        return {
            len: (last.innerText || '').length,
            generating: !!document.querySelector('button[aria-label*="停止"]')
        };
    }""")

    if info['len'] > 0 and info['len'] == last_len and not info['generating']:
        stable_count += 1
    else:
        stable_count = 0
    last_len = info['len']

    if stable_count >= 6 and not info['generating'] and last_len > 0:
        break
    time.sleep(1)
```

### 复制到剪贴板

```python
proc = subprocess.Popen(
    ['powershell', '-Command', '$input | Set-Clipboard'],
    stdin=subprocess.PIPE, text=True
)
proc.communicate(input=reply)
```

---

## Cookie过期问题

豆包Cookie约 **4天** 过期（服务器端session有效期）。

### ⚠️ Cookie expires字段不可靠（关键陷阱！）

Cookie文件中的 `expires` 时间戳**不能**作为登录态是否有效的判断依据。

**实测**：2026-05-11检查时，Cookie文件中sessionid的expires为2026-06-06（还有26天），但服务器端session已过期。

**原因**：服务器端session有效期（~4天）远短于Cookie的expires字段值。Cookie的expires只是浏览器端存储过期时间，与服务器端session是否存活无关。

**正确做法**：始终用 `is_logged_in()` 判断，不要检查Cookie文件的时间戳。

### 过期症状
- URL重定向到 `?from_logout=1`
- `is_logged_in()` 返回false
- 页面显示"登录"按钮

### 重新登录（半自动流程）

AI执行：
```bash
# 1. 创建schtasks（用bat包装，避免路径空格问题）
ssh Administrator@192.168.0.107 "schtasks /Create /SC ONCE /TN doubao_login /TR 'C:\Users\Administrator\doubao_login_run.bat' /ST 00:00 /IT /F && schtasks /Run /TN doubao_login"

# 2. 脚本自动：弹出浏览器 + 播放提示音 + 窗口置顶
# 3. 主人听到提示音，去桌面扫码登录
# 4. 脚本自动保存Cookie（存两次）
```

---

## DOM结构关键选择器

| 元素 | 选择器 | 备注 |
|------|--------|------|
| 回复内容 | `.flow-markdown-body` | 最后一个是最新回复 |
| 输入框 | `textarea` | **不是** contenteditable |
| 停止生成按钮 | `button[aria-label*="停止"]` | 回复进行中可见 |
| 登录按钮 | `button` innerText==`登录` | 出现=未登录 |

---

## 陷阱汇总

### 1. Cookie保存不能过滤domain
v2只保存domain含'doubao'的Cookie，漏掉关键Cookie。v3保存所有Cookie。

### 2. Cookie expires不可靠
服务器端session ~4天过期，Cookie文件expires可能到下个月。只能用is_logged_in()判断。

### 3. 登录后Cookie要存两次
有些Cookie延迟生成（如refresh token），第一次存完后等2秒再存一次。

### 4. SSH启动的窗口不在前台
通过SSH/schtasks启动的进程，窗口不会自动置顶。必须用Win32 API SetForegroundWindow。

### 5. schtasks路径含空格会报错
`python C:\Users\Administrator\doubao_lite.py login` 路径被schtasks截断。必须用bat文件包装。

### 6. sameSite='None'会导致Playwright报错
Playwright不接受sameSite='None'，注入Cookie时需跳过或改值。

### 7. Edge路径含空格
`C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe` 路径有空格，Python字符串处理时需注意。

### 8. Edge不是Chromium（V4重大教训！）
用户主力浏览器是Edge（8个进程），Playwright的Chromium无法驱动豆包AI回复。必须用Edge executable_path参数：
```python
browser = p.chromium.launch(
    executable_path='C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
    ...
)
```

### 9. 豆包新对话URL是/chat/new（不是/chat/带ID）
`https://www.doubao.com/chat/new` 会创建真正新对话（只有3个气泡）。旧对话URL带ID。

### 10. Cookie缺__Secure-passport_csrf_token（关键缺失）
当前保存的25个Cookie中缺少`__Secure-passport_csrf_token`，可能导致AI功能受限。重新登录时需确认完整保存所有Cookie。
### 11. **豆包触发CAPTCHA验证码（V5核心发现，2026-05-11）**

豆包AI对Playwright发送消息后**不回复**，根因是**触发了CAPTCHA验证码**（图片拖拽验证）：
- 截图确认：用户消息左侧红色感叹号，页面中央弹出"可以用于照明的物品"图片验证
- AI回复被验证码阻断，不是账号被限，不是指纹检测
- Windows端和Linux端Playwright均触发此验证码

**主人铁律：验证码必须转人工，不要试图绕过！**

正确做法：
1. 检测到验证码弹窗 → 截图保存 → 通知主人
2. 主人在Windows端手动完成验证
3. 验证通过后继续自动化流程

**验证码检测选择器**：`[class*="captcha"], [class*="verify"], [class*="challenge"]`

### 12. **持久化登录态：必须用launch_persistent_context（V5关键教训）**

`browser.new_context()` + Cookie注入 = 每次都是全新环境，登录态无法保持。这就是"为什么每次都要重新登录"。

**正确做法**：`launch_persistent_context` 指向专用User Data目录，登录一次后Cookie/localStorage/sessionStorage全部持久化：
```python
context = p.chromium.launch_persistent_context(
    USER_DATA_DIR,  # 专用目录，如 /tmp/doubao/doubao_profile
    headless=True,
    proxy={"server": "http://127.0.0.1:7890"},  # Linux端必须显式传代理！
    args=["--disable-blink-features=AutomationControlled"],
)
```

**为什么Windows浏览器能保持登录好几天**：Edge用的是固定User Data目录（`C:\Users\Administrator\AppData\Local\Microsoft\Edge\User Data`），所有状态都在里面。Playwright每次new_context是空的。

### 13. **Linux端Playwright必须显式配置代理**

Playwright不会继承环境变量的`http_proxy`/`https_proxy`，必须显式传参：
```python
proxy={"server": "http://127.0.0.1:7890"}
```
否则报 `net::ERR_PROXY_CONNECTION_FAILED`。

### 14. **豆包页面networkidle会超时**

豆包页面有持续的网络请求（WebSocket长连接等），`wait_for_load_state("networkidle")` 会超时。用 `domcontentloaded` + `time.sleep(5)` 代替。

### 15. **Linux端豆包自动化方案（V5, 2026-05-11）**

Linux端（1号节点）运行Playwright headless + 代理 + persistent context：

```
Playwright headless (Linux)
  ├── proxy: http://127.0.0.1:7890
  ├── persistent context: /tmp/doubao/doubao_profile
  ├── Cookie: 自动从User Data目录加载
  └── 验证码/登录 → 弹Windows端Edge → 主人手动操作
```

**脚本位置**：`/tmp/doubao/doubao_linux.py`

**登录流程**：
1. Linux端检测到未登录 → SSH到Windows端用schtasks启动Edge打开豆包
2. 播放提示音（Alarm05.wav）
3. 主人在Windows端手动登录
4. Linux端轮询同步Cookie（从Windows端拉取doubao_cookies.json）
5. Cookie注入后刷新页面，验证登录成功
6. 后续操作在Linux端headless完成

**关键**：persistent context让登录态在Linux端也能持久保持，不用每次都重新登录。

---

### 16. **SSH远程执行中文内容编码问题（2026-05-12发现）**

通过SSH从Linux连接Windows执行命令时，返回包含中文的输出会触发UTF-8解码错误：
```
'utf-8' codec can't decode byte 0xcb in position 0: invalid continuation byte
```

**根因**：Windows SSH服务返回的编码不是标准UTF-8，Linux端SSH客户端解码失败。

**三种解决方案**（按推荐优先级）：
1. **写.py脚本文件**（最可靠）：通过SSH写Python脚本到Windows，脚本内`sys.stdout.reconfigure(encoding='utf-8')`，然后`cmd /c "python script.py"`执行。中文输出正常显示。
2. **PowerShell base64**：`powershell -Command "[Convert]::ToBase64String([IO.File]::ReadAllBytes(path))"` → Linux端`base64 -d`解码。适合读取已有文件。
3. **cmd /c直接执行**：`ssh Administrator@192.168.0.107 "cmd /c \"cd /d ... && python script.py\""` — 实测中文输出可正常通过SSH管道。

**不工作的方式**：
- `ssh ... "powershell -Command \"Get-Content file -Encoding UTF8\""` — 编码仍然失败
- `mcp_win_tools_win_exec` 的SSH fallback — 同样编码失败
- `mcp_win_tools_win_fetch` — WinRM失败时无SSH fallback

**WinRM状态**（2026-05-12）：端口5986不监听，`mcp_win_tools_win_*`的WinRM通道不可用，SSH fallback有编码问题。**当前只能用terminal直接SSH**。

---

## 与CDP方案对比

| | CDP直连 | Playwright独立 |
|---|---|---|
| 登录态 | 复用Chrome | 独立Cookie |
| 登录态有效期 | Chrome关闭前 | ~4天 |
| 需要杀Chrome | **是**（不可接受） | 否 |
| Cookie管理 | 自动 | 需手动刷新 |
| 复杂度 | 低 | 高 |
