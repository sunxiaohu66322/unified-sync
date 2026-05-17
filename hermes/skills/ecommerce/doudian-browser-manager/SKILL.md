---
name: doudian-browser-manager
version: 8.4
description: 12个抖店登录态与浏览器管理——独立User Data目录+Profile Native持久化+反检测+只读防火墙
trigger: 抖店浏览器管理、店铺登录态保活、Cookie管理、多店铺浏览器操作、抖音视频下载、Cookie导入转换
---

# 抖店浏览器管理方案 v8.2

## 铁律（不可动摇）

**⚠️ BrowserClaw局限性（2026-05-11关键发现）：BrowserClaw Bridge是subprocess模式不是HTTP服务，无法控制已登录的Chrome实例（User Data被占用）。CDP端口9222也无法监听（Chrome用User Data时跳过CDP）。**

**正确方案**：用Playwright `launch_persistent_context(user_data_dir=...)` 直接加载User Data，截图后立即关闭。这是当前唯一可行的browser_snapshot方式。**

**降级链**：
1. `launch_persistent_context` → 直接加载User Data截图（当前主力）
2. BrowserClaw → 仅用于无User Data的新浏览器会话
3. CDP direct → 已废弃（User Data锁定问题）

遇到snapshot盲区（纯div无ARIA role的交互元素，如抖店登录页的"邮箱登录"switch），用 `click_by_text()` 原子操作降级，绝不换方案。

验证码处理流程：检测到验证码 → 页面弹到最前端 → 渐进式响铃 → 等主人处理。不要尝试自动过验证码。

## ⚠️ 关键原则：User Data优先，Cookie已废弃

**主人明确指令（2026-05-11）：抖店登录不需要存储Cookie，应该用Chrome User Data文件保存登录态。**

- User Data目录（`C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\shop_XX\User Data`）是登录态的唯一可靠来源
- **如果User Data存在且大小>100MB，则登录态有效，不要尝试重新登录或刷新Cookie**
- 只有当Chrome无法用User Data启动时才需要重新登录
- `state.json`（Cookie导出文件）效果差，已废弃，不要生成或依赖

**验证User Data登录态（最快方式）**：
```python
# base64编码绕过Windows SSH编码问题
PAYLOAD = '''
from playwright.sync_api import sync_playwright
user_data = r"C:\\Users\\Administrator\\AppData\\Roaming\\DouDianBrowsers\\shop_01\\User Data"
with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(user_data_dir=user_data, headless=True)
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto("https://fxg.jinritemai.com/ffa/mshop/homepage/index")
    page.wait_for_timeout(5000)
    print(f"URL={page.url}")
    ctx.close()
'''
ENCODED = subprocess.run(["base64", "-w0"], input=PAYLOAD.encode(), capture_output=True).stdout.decode().strip()
subprocess.run(["ssh", "administrator@192.168.0.107",
    f"powershell -Command \"[System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String('{ENCODED}')) | python -\""],
    capture_output=True, text=True)
```

## 架构

**主系统：1号Linux (192.168.0.194)**
- VNC :1 桌面（端口5901）+ noVNC（端口6080）
- Chrome CDP + BrowserClaw Bridge v2.1
- 所有浏览器自动化都在1号Linux执行
- cookie_keeper.py v3.0 Linux版：`/home/simon/doudian/cookie_keeper.py`

**备用系统：3号Windows (192.168.0.107)**
- 仅在1号不可用时使用
- schtasks /IT 方案仍有效，但链路更长

**BrowserClaw是唯一浏览器自动化方案，不得降级回Playwright MCP。**

## 部署位置
- 3号节点(192.168.0.107): `C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\doudian_manager.py`
- 备份目录: `C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\backups\shop_XX\`
- 日志: `C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\logs\manager.log`

## 命令
```bash
# 单店保活
python doudian_manager.py keepalive SHOP_ID

# 每日分散保活循环
python doudian_manager.py cycle

# 打开店铺（--show显示浏览器，--write禁用只读防火墙）
python doudian_manager.py open SHOP_ID [--show] [--write]

# 验证登录态
python doudian_manager.py validate SHOP_ID

# 查看状态
python doudian_manager.py status
```

## 关键技术
- playwright-stealth v2.0.3: `Stealth().apply_stealth_async(ctx)` 对整个context生效
- 只读防火墙: `ctx.route('https://*.jinritemai.com/**', block_mutations)` 拦截POST写操作
- DPAPI: `win32crypt.CryptProtectData/UnprotectData` 加密storageState备份
- 保活频率: 每24小时，12店随机分散，失败后30分钟内重试3次

## DeepSeek审查记录
- v8.0: 3个致命（storageState循环依赖/集中保活/集中登录）
- v8.1: 3个新致命（SingletonLock/设备指纹/Profile损坏无恢复）
- v8.2: 修复CRIT-4(独立目录)+HIGH-1(弃用browser-use)+HIGH-2(Playwright route防火墙)
- CRIT-5(设备指纹): 同一主体多店可接受，需在抖店后台报备
- CRIT-6(备份过时): 每次保活后自动备份，已修复

## ⚠️ cookie_keeper.py 已废弃（2026-05-11）

**cookie_keeper.py 基于Cookie保活方案，已被主人废弃。**

主人原话："这种抖店登录不需要存储 cookie，应该是做那种保存 data 文件的，比做 cookie 的效果好，cookie 几乎就已经没有用了，不要做 cookie 相关的东西了。"

**正确做法**：直接用User Data启动Chrome验证登录态，不需要刷新Cookie。如果Chrome启动后URL是主页（不含login）则登录有效。

**正确做法（2026-05-11更新）**：直接用User Data启动Chrome验证登录态，不需要刷新Cookie。如果Chrome启动后URL是主页（不含login）则登录有效。cookie_keeper.py已废弃，不再使用。

### MCP Server SSH传Python脚本方式（2026-05-11验证）

**MCP Server的stdin被MCP JSON-RPC协议占用，不能再用stdin给SSH传数据。必须用临时文件方式：**

```python
PAYLOAD = '''# Python code - must not contain backslashes in strings!
from playwright.sync_api import sync_playwright
user_data = r"C:\\Users\\Administrator\\AppData\\Roaming\\DouDianBrowsers\\shop_01\\User Data"
# ... rest of code
'''
ENCODED = subprocess.run(["base64", "-w0"], input=PAYLOAD.encode(), capture_output=True).stdout.decode().strip()
subprocess.run([
    "ssh", "Administrator@192.168.0.107",
    f"powershell -Command \"[System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String('{ENCODED}')) | python -\""
], capture_output=True, text=True)
```

**注意**：Python代码中的路径用双反斜杠（`\\`），避免base64编码时转义问题。
**PowerShell传$script时用单引号包围ENCODED变量，防止bash变量展开。**

**关键点**：
- PowerShell的`[System.Convert]::FromBase64String()`接受base64字符串
- 必须用`powershell -Command`而不是`pwsh -Command`（3号没有PowerShell Core）
- **临时文件方式（更可靠）**：先写脚本到 `C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\tmp_snapshot.py`，再通过SSH执行

### Windows SSH Python执行技巧

Windows SSH（3号节点）执行Python脚本时，如果包含中文或特殊字符，会遇到UTF-8/GBK编码问题。**使用base64绕过**：

```python
PAYLOAD = '''
# Python code here - no Chinese, pure ASCII
print("hello")
'''
ENCODED = subprocess.run(["base64", "-w0"], input=PAYLOAD.encode(), capture_output=True).stdout.decode().strip()
subprocess.run([
    "ssh", "administrator@192.168.0.107",
    f"powershell -Command \"[System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String('{ENCODED}')) | python -\""
], capture_output=True, text=True)
```

**关键点**：
- PowerShell的`[System.Convert]::FromBase64String()`接受base64字符串
- 必须用`powershell -Command`而不是`pwsh -Command`（3号没有PowerShell Core）
- Python代码中如果有中文，需要先encode('utf-8')再base64，输出到文件再读取

### Linux版 v3.1 关键特性
- **CDP WebSocket直连引擎**（主）+ BrowserClaw Bridge（备用）——ariaSnapshot在抖店登录页超时，CDP Runtime.evaluate完美替代
- **串行模式**（start→check→kill）——1号Linux只有15GB RAM，不能同时跑12个Chrome。每次只启动1个，检查完杀掉，再启动下一个
- Fernet加密（替代DPAPI，跨平台）
- fcntl文件锁（替代msvcrt）
- ss命令（替代netstat）
- cron定时调度（替代schtasks）
- 双重Cookie校验（URL + 页面元素检测password输入框+登录按钮）
- 验证码检测 → captcha-alert服务(POST http://127.0.0.1:8091/captcha-alert)
- Chrome启动参数：`--remote-allow-origins=* --disable-notifications --disable-session-crashed-bubble --disable-external-intent-requests --proxy-server="http://127.0.0.1:7890"`

### CLI命令
```bash
# 1号Linux
python3 /home/simon/doudian/cookie_keeper.py check          # 全店巡检
python3 /home/simon/doudian/cookie_keeper.py keepalive KEY  # 单店保活
python3 /home/simon/doudian/cookie_keeper.py status        # 快速状态
python3 /home/simon/doudian/cookie_keeper.py cron 12       # 注册12h定时
```

### CLI命令
```bash
python cookie_keeper.py check          # 全店巡检
python cookie_keeper.py keepalive KEY  # 单店保活 (e.g. shop_03)
python cookie_keeper.py status         # 快速状态(不启动浏览器)
```

### 12店账号配置（⚠️ 已核实，2026-05-12校正）

| 店铺 | 店铺名 | 邮箱 | CDP端口 | 备注 |
|------|--------|------|---------|------|
| shop_01 | 江西乐群云家居有限公司专卖店 | **sundoudian00@163.com** (主人账号) | 19301 | User Data目录空，待登录 |
| shop_02 | 江西乐群家居旗舰店 | sundoudianqijian02@163.com | 19302 | |
| shop_03 | 江西乐群业家居旗舰店 | sundoudianqijian03@163.com | 19303 | |
| shop_04 | 福建诚发电子商务有限公司专卖店 | sundoudianqijian04@163.com | 19304 | |
| shop_05 | 江西志诚发家居专卖店 | sundoudianqijian05@163.com | 19305 | |
| shop_06 | 乐群家居旗舰店 | sundoudianqijian06@163.com | 19306 | |
| shop_07 | 元乐群云家居专卖店 | sundoudianqijian07@163.com | 19307 | |
| shop_08 | 江西乐群云家居有限公司368专卖店 | sundoudianqijian08@163.com | 19308 | |
| shop_09 | 江西乐诚发家居专卖店 | sundoudianqijian09@163.com | 19309 | |
| shop_10 | 乐群商贸店 | sundoudian10@163.com(小猪管理器) | 19310 | |
| shop_11 | CAIDAY KESHY商贸家居专卖店 | sundoudian10@163.com | 19311 | |
| shop_12 | 更多(需升级) | sundoudian10@163.com | 19312 | |

**密码**: Yxh6557259（sundoudianqijian系列）；**sundoudian00@163.com密码需主人提供**

**重要**: cookie_keeper.py v1.0只配置了sundoudianqijian01~09，不含sundoudian00@163.com。sundoudian00@163.com是主人专用账号，shop_01的User Data目录目前为空，必须重新登录。

### DeepSeek审查关键发现（v1.0漏洞，v2.0必须修复）
1. 🔴 Cookie判定只看URL含"login"→假阳性/假阴性，需URL+snapshot+API三重校验
2. 🔴 无自动调度→必须schtasks定时+文件锁
3. 🔴 验证码等待死锁串行队列→超时跳过+状态记忆+不重复报警
4. 🔴 验证码窗口RDP可能不可见→检测活动会话ID
5. 🔴 凭据明文存储→AES加密或Credential Manager
6. 🟡 Chrome健康检查缺失→CDP心跳+自愈重启
7. 🟡 串行耗时>2h易重叠→互斥锁
8. 🟡 Chrome常驻资源泄漏→定期重启+storageState恢复

详见 `references/cookie-keeper-review.md`

## Phase状态
- Phase 0 ✅ 目录创建+技术验证
- Phase 2 ✅ 框架代码部署
- Phase 1 ✅ 店铺2(sundoudian10)已登录成功+企业选择+小猪授权完成
- **重大发现：12个店铺全部在小猪管理器里！** 只需1个账号登录即可操作所有店铺
- **账号1: sundoudianqijian01@163.com** — 待确认密码和对应店铺
- **账号2: sundoudian10@163.com** — 已验证，企业选择→抖店工作台
- Phase 3 ⏳ Telegram通知+监控
- Phase 4 ⏳ Level 2 OAuth降级

## BrowserClaw 操控模式（推荐，省77% token）

**推荐使用 BrowserClaw 替代 CDP 模式进行 AI 操控**。BrowserClaw 用 accessibility tree + ref 定位，比 Playwright MCP 省 77% token，操作更精准。

### 架构
```
1号Linux → SSH → 3号Python → stdin/stdout → Node.js bridge → BrowserClaw → Playwright → Edge
```

### 部署文件
- Node.js bridge: `C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\browserclaw_bridge.js`
- Python bridge: `C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\browserclaw_bridge.py`
- BrowserClaw npm: 全局安装 v0.19.0

### 用法
```python
import sys
sys.path.insert(0, r'C:\Users\Administrator\AppData\Roaming\DouDianBrowsers')
from browserclaw_bridge import BrowserClawBridge

bc = BrowserClawBridge()

# 方式1: 连接已有 Edge CDP（推荐，复用已登录的浏览器）
bc.connect(cdp_url='http://127.0.0.1:9224')

# 方式2: 启动新浏览器
bc.launch(headless=False, stealth=True)

# 导航
bc.navigate('https://fxg.jinritemai.com/login/common', wait_ms=5000)

# Snapshot - 核心功能，返回 accessibility tree
snap = bc.snapshot()
# snap['snapshot'] → 精简文本（3-5K字符 for 登录页，~135K for 小猪管理器）
# snap['refs']     → ref → {role, name} 映射
# snap['stats']    → {lines, chars, refs, interactive}

# 按 ref 点击
ref, line = bc.find_ref_by_text('邮箱登录')
bc.click(ref, wait_ms=1000)

# ⚠️ 页面变化后必须重新 snapshot！ref 会失效！
snap = bc.snapshot()

# 按 role 查找元素
textboxes = bc.find_refs_by_role('textbox')  # → [(ref, info), ...]

# 输入文字（自动降级：fill失败→type）
bc.type_text('e22', 'sundoudian10@163.com')

# 关闭
bc.exit()
```

### BrowserClaw vs CDP 模式 vs MCP Bridge 对比
| 维度 | MCP Bridge (已弃用) | CDP 模式 | BrowserClaw (推荐) |
|------|-------------------|---------|-------------------|
| Snapshot 大小 | 10-20K 字符 | N/A (手动DOM) | 3-5K (登录页) |
| Token 消耗 | ~15K/步 | ~8K/步 | ~4K/步 |
| 元素定位 | DOM ref | CSS selector | Accessibility ref + role + name |
| 通信方式 | HTTP (curl) | SSH + Python | SSH + Python stdin/stdout |
| 稳定性 | 超时频繁 | 稳定 | 稳定 |
| 反检测 | 无 | stealth 2.0.3 | 内置 stealth |
| LLM 友好度 | 低 | 中 | 高 |

### BrowserClaw 元素定位降级链（重要！）

当BrowserClaw snapshot找不到目标元素时，按以下顺序降级：

1. **snapshot** — 先看accessibility tree，大多数语义元素都能找到
2. **click_by_text('文本')** — 非语义div（无ARIA role的纯CSS元素）snapshot看不到，但原子操作可以按文本点击
3. **click_by_role('button', name='xxx')** — 按ARIA角色+名称定位
4. **Playwright CDP CSS selector** — 最后手段，用page.locator()直接操作

**典型案例**：抖店登录页的"邮箱登录"switch是`<div class="account-center-switch-button switch-switch false email">`，无ARIA role，snapshot完全看不到。但`bc.click_by_text('邮箱登录')`可以成功点击。

**错误做法**：snapshot找不到就立刻跳到Playwright CSS selector——跳过了中间两层原子操作，浪费了BrowserClaw的优势。

### BrowserClaw 关键陷阱
- **ref 在页面变化后失效！** 每次点击/导航后必须重新 snapshot()
- **fill() 可能失败**，自动降级到 type()（先聚焦再键盘输入）
- **headless 模式下 SPA 可能不渲染**，用 headless=False 或等更久
- **SSRF 策略**：3号有代理，bridge 已内置 allowInternal: true
- **复杂页面 snapshot 大**：小猪管理器 ~135K 字符，但仍比 MCP DOM 小 75%
- **中文乱码**：SSH 终端中文显示乱码，但数据正确。输出到文件再 scp 回来看

详细用法见 `browserclaw-bridge` skill。

## 1号Linux VNC桌面方案（新，推荐优先尝试）

1号Linux已安装Xfce + TigerVNC(端口5901)，可直接在1号运行有头浏览器。

**优势**：零远程依赖、无Session 0问题、链路最短（1号Hermes→本地Playwright→本地Chromium）

**适用场景**：抖店登录、后台操作、表单填写等不需要GPU的操作

**操作流程**：
1. 确保VNC运行：`vncserver :1 -geometry 1280x800 -depth 24 -localhost no`
2. 主人通过RealVNC Viewer连接 `192.168.0.194:5901`（密码Hermes2026!）可看到桌面
3. 设置 `DISPLAY=:1`，用Playwright或BrowserClaw启动有头Chromium
4. 验证码时主人直接在VNC桌面手动操作

**限制**：1号无GPU，不适合大量并发浏览器或需要GPU渲染的场景

**注意**：
- 1号PORT_GUARD防火墙必须放行5901端口（已添加并持久化到/etc/iptables/rules.v4）
- noVNC也已部署：`websockify --web=/usr/share/novnc 6080 localhost:5901`，浏览器访问 `http://192.168.0.194:6080/vnc.html`，6080端口已放行

**VNC连接陷阱（实测）**：
- TigerVNC默认`-SecurityTypes VncAuth,TLSVnc`，RealVNC Viewer连接会超时（"Timed out waiting for a response"）
- **修复**：重启VNC时只用VncAuth：`vncserver :1 -geometry 1280x800 -depth 24 -localhost no -SecurityTypes VncAuth`
- 原因：RealVNC Viewer与TigerVNC的TLS握手不兼容，去掉TLS后纯VncAuth正常

**Chrome启动模式选择（1号Linux）**：
- **有头模式（推荐）**：`DISPLAY=:1 google-chrome-stable ...` — VNC桌面可见，验证码可人工处理
- **Headless模式**：`google-chrome-stable --headless=new ...` — 无需DISPLAY，但验证码无法人工处理
- **关键**：1号Linux默认无DISPLAY环境变量！不加`--headless=new`也不设`DISPLAY=:1`，Chrome启动会失败（CDP端口无响应）
- **启动后验证**：`curl -s http://127.0.0.1:PORT/json/version` 返回Browser信息才算成功
- **启动失败排查**：检查DISPLAY、检查SingletonLock残留、检查端口冲突

**CDP操控SPA页面点击技巧**：
- React SPA中 `.click()` 方法经常不触发导航（如开放平台的"入驻"按钮）
- **降级方案1**：`document.elementFromPoint(x, y).click()` — 先用getBoundingClientRect获取坐标，再用elementFromPoint精确定位
- **降级方案2**：CDP `Input.dispatchMouseEvent` — 最底层方式，模拟真实鼠标事件
- **降级方案3**：直接导航URL（如果知道目标URL）— 最可靠但需提前知道路径
- **典型失败案例**：开放平台"入驻"按钮用`.click()`无反应，`elementFromPoint`才成功

## CDP远程调试模式（备选）

BrowserClaw 无法使用时的备选方案。直接用 Playwright CDP 连接 Edge。

### 架构
```
1号Linux → SSH → 3号Python脚本 → Playwright CDP连接 → Edge(9224端口)
```

### 启动Edge（CDP模式）
```bash
# 通过schtasks在Console会话启动Edge（Session 0不可见！）
ssh Administrator@192.168.0.107 "schtasks /Create /SC ONCE /TN DoudianV8 /TR \"cmd /c start msedge --remote-debugging-port=9224 --user-data-dir='C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\shop_02\User Data' https://fxg.jinritemai.com/login/common\" /ST 00:00 /F"
ssh Administrator@192.168.0.107 "schtasks /Run /TN DoudianV8"
```

### CDP连接
```python
from playwright.async_api import async_playwright
pw = await async_playwright().start()
browser = await pw.chromium.connect_over_cdp("http://127.0.0.1:9224")
ctx = browser.contexts[0]
page = [p for p in ctx.pages if "login" in p.url][0]
```

### ⚠️ 关键：evaluate().click() vs Playwright click()
- `page.evaluate("el.click()")` — **不触发React事件**，点击卡片不会跳转
- `page.locator(...).click()` — **触发完整鼠标事件链**，React组件正常响应
- **必须用Playwright原生click！**

### 企业选择页DOM结构（sundoudian10@163.com验证）
登录成功后，如果账号关联多个主体，会出现企业选择页：
- URL: 仍然是 `https://fxg.jinritemai.com/login/common`
- 两个卡片: `[class*="index_roleItem"]` (cursor=pointer)
  - **卡片1**: 抖店工作台 → `[class*="leftUpperLabel"]`="抖店工作台" + `[class*="introName"]`="江西乐群云家居有限公司专卖店"
  - **卡片2**: 企业工作台 → `[class*="leftUpperLabel"]`="企业工作台" + `[class*="introName"]`="compass_686cc665..."
- **必须点击卡片1（抖店工作台）！** 点击卡片2会进入企业工作台（不是抖店）
- 用Playwright click: `page.locator('[class*="index_roleItem"]').first.click()`
- 点击后跳转到: `https://fxg.jinritemai.com/ffa/mshop/homepage/index`

### 完整登录流程（CDP模式）
```python
# 1. 连接CDP
browser = await pw.chromium.connect_over_cdp("http://127.0.0.1:9224")
ctx = browser.contexts[0]
page = [p for p in ctx.pages if "login" in p.url][0]

# 2. 切换邮箱登录 — 关键！不是"邮箱登录"tab，是switch按钮
#    登录页默认是手机验证码模式，必须点这个switch才能切到邮箱
#    推荐方式：BrowserClaw原子操作（不依赖snapshot ref）
#    bc.click_by_text('邮箱登录')  # ← 优先用这个！
#    备用方式：CSS selector（BrowserClaw不可用时）
email_switch = page.locator('[class*="switch-switch"][class*="email"]')
if await email_switch.count() > 0:
    await email_switch.click()
else:
    # 备用：遍历找"邮箱登录"文字
    await page.evaluate("""() => {
        const all = document.querySelectorAll('div, span, a, li');
        for (const el of all) {
            if (el.textContent.trim() === '邮箱登录' && el.children.length === 0) {
                el.click(); break;
            }
        }
    }""")

# 3. 填写邮箱密码（evaluate更可靠，不受编码影响）
await page.evaluate(f"""() => {{
    const inputs = document.querySelectorAll('input');
    for (const inp of inputs) {{
        if (inp.placeholder && inp.placeholder.includes('邮箱')) {{
            inp.focus(); inp.value = '{EMAIL}';
            inp.dispatchEvent(new Event('input', {{bubbles: true}}));
            inp.dispatchEvent(new Event('change', {{bubbles: true}}));
        }}
        if (inp.type === 'password') {{
            inp.focus(); inp.value = '{PASSWORD}';
            inp.dispatchEvent(new Event('input', {{bubbles: true}}));
            inp.dispatchEvent(new Event('change', {{bubbles: true}}));
        }}
    }}
}}""")

# 4. 勾选协议checkbox（不勾选则登录按钮disabled）
await page.evaluate("""() => {
    const cb = document.querySelector('input[type="checkbox"]');
    if (cb && !cb.checked) cb.click();
}""")

# 5. 检测验证码 → 蜂鸣+置顶 → 等人工
has_captcha = await page.evaluate("() => !!document.querySelector('[class*=\"DragController\"]')")

# 6. 点击登录（Playwright click，不用evaluate）
try:
    await page.locator('button.account-center-action-button').click(timeout=10000)
except:
    await page.locator('button.account-center-action-button').click(force=True, timeout=5000)

# 7. 等待验证码通过（蜂鸣提醒人工处理）
# ... wait_captcha loop ...

# 8. 企业选择页 → 点击第一个roleItem（抖店工作台）
await page.locator('[class*="index_roleItem"]').first.click()

# 9. 等待跳转到抖店后台
await page.wait_for_url(lambda url: "login" not in url.lower())

# 10. 保存Cookie
await ctx.storage_state(path=state_path)
```

### Edge启动方式（3号Windows节点）

SSH的`cmd /c start`无法启动GUI程序（Session 0隔离，Edge窗口不可见）。

**正确方式：WMI在Console会话启动**
```python
import subprocess
cmd = f'"{EDGE_PATH}" --remote-debugging-port=9224 --user-data-dir="{user_data}" {url}'
result = subprocess.run(
    ["powershell", "-Command",
     f"$proc = Invoke-WmiMethod -Path Win32_Process -Name Create -ArgumentList '{cmd}'; $proc.ProcessId"],
    capture_output=True, text=True, timeout=15
)
```

**schtasks /IT也可以**，但需要精确计算时间，不如WMI直接。

## 远程浏览器操控（Playwright MCP via Bridge）— 已弃用

~~通过3号MCP Bridge(9120)的Playwright MCP，可以从1号直接操控3号浏览器~~

**弃用原因**：MCP Bridge+Playwright MCP组合不稳定，超时频繁。改用CDP远程调试模式（见上方）。

### 连接链路（已弃用）
```
1号Linux → curl POST http://192.168.0.107:9120/mcp/call → Playwright MCP → headless Chrome
```

### 核心API调用模式（已弃用）
```bash
# 导航
curl -s -X POST http://192.168.0.107:9120/mcp/call \
  -H "Content-Type: application/json" \
  -d '{"server":"playwright","tool":"browser_navigate","arguments":{"url":"https://fxg.jinritemai.com/login/common"}}'

# DOM快照（替代截图！截图base64太大导致MCP超时）
curl -s -X POST http://192.168.0.107:9120/mcp/call \
  -H "Content-Type: application/json" \
  -d '{"server":"playwright","tool":"browser_snapshot","arguments":{}}'

# 点击元素（用ref=标识符）
curl -s -X POST http://192.168.0.107:9120/mcp/call \
  -H "Content-Type: application/json" \
  -d '{"server":"playwright","tool":"browser_click","arguments":{"target":"e16"}}'

# 填写输入框
curl -s -X POST http://192.168.0.107:9120/mcp/call \
  -H "Content-Type: application/json" \
  -d '{"server":"playwright","tool":"browser_type","arguments":{"target":"e111","text":"sundoudian00@163.com"}}'
```

### 抖店登录页DOM结构（已验证）
- 登录页URL: `https://fxg.jinritemai.com/login/common`（不是 `/author/login/account`，那个404）
- 手机登录tab / 邮箱登录tab: 两个generic元素，点击切换
- 邮箱输入框: `textbox "请输入邮箱"`
- 密码输入框: `textbox "密码"`
- 协议复选框: `checkbox`（需勾选后登录按钮才激活）
- 登录按钮: `button "登录"`（disabled→可点击，取决于表单+协议状态）

### ⚠️ 关键：Chrome启动必须加3个禁弹窗参数

抖店后台(fxg.jinritemai.com)会触发3种Chrome弹窗，严重干扰自动化操作：
1. **通知权限请求** ("wants to show notifications") → `--disable-notifications`
2. **页面恢复提示** ("Restore pages? Chrome didn't shut down correctly") → `--disable-session-crashed-bubble`
3. **外部程序启动请求** ("wants to open this application") → `--disable-external-intent-requests`

**所有Chrome启动命令必须加这3个参数！** 否则弹窗会阻断CDP操作。

额外推荐参数（减少干扰）：
- `--disable-features=TranslateUI,NotificationPermissionRequest` — 禁止翻译提示和通知权限弹窗
- `--disable-infobars` — 禁止信息栏（如"Chrome正受自动化测试软件控制"）
- `--disable-popup-blocking` — 禁止弹窗拦截（某些操作需要弹窗）

另外 `--remote-allow-origins=*` 也是必须的，否则WebSocket CDP连接返回403 Forbidden。

### ⚠️ 关键：GeeTest滑块验证码
邮箱+密码填写后点击登录，会弹出iframe内的极验(GeeTest)滑块拼图验证码：
- iframe内结构: basicImg(背景) + actionImg(拼图块) + 拖拽按钮
- **headless模式下自动化过验证码极难**：极验有行为检测（鼠标轨迹、拖拽速度、加速度模式）
- `browser_take_screenshot` 返回base64数据太大，会导致MCP调用超时
- **推荐方案**：用`--show`可见模式启动Edge，RDP手动拖滑块，Cookie自动持久化

### ⚠️ 关键陷阱：截图 vs DOM快照
**不要用截图来理解页面！** 用`browser_snapshot`获取DOM YAML快照：
- 截图(`browser_take_screenshot`): base64数据量大，MCP超时；需要视觉模型二次解读
- DOM快照(`browser_snapshot`): 文本YAML，直接可读，包含ref标识符用于后续操作
- 用户明确要求："没有那种浏览器可以直接让你看到网页的代码来进行相关的操作吗？"

### Playwright MCP进程管理
- MCP servers按需启动（首次`/mcp/call`时自动启动），不会随Bridge自启
- 如果MCP调用超时/卡死：杀掉Playwright子进程 + 清理`mcp-chrome-*`目录
```bash
# 查看MCP状态
curl -s http://192.168.0.107:9120/health
# 杀卡死的Playwright进程
ssh Administrator@192.168.0.107 "taskkill /F /IM chrome.exe"
# 清理残留浏览器profile
ssh Administrator@192.168.0.107 "powershell -Command \"Remove-Item -Recurse -Force 'C:\WINDOWS\system32\config\systemprofile\AppData\Local\ms-playwright\mcp-chrome-*'\""
```

## 双引擎 MCP 自动化总线（2026-05-10 架构决策）

**影刀已废弃**，转向自建双引擎MCP自动化总线。基于Gemini方案论证+实际环境适配。

### 架构总览

```
主人下指令 → Hermes/Claude Code → MCP Tool调用
                                        ↓
                    ┌───────────────────────────────────┐
                    │     MCP Server (Python)           │
                    │  ┌─────────────┐ ┌─────────────┐ │
                    │  │ 轨一: DOM引擎 │ │ 轨二: 视觉引擎│ │
                    │  │ Playwright   │ │ Ui.Vision   │ │
                    │  │ +BrowserClaw │ │ +CLI调用    │ │
                    │  └─────────────┘ └─────────────┘ │
                    └───────────────────────────────────┘
                              ↓
                    ┌───────────────────────┐
                    │  3号Windows Chrome    │
                    │  shop_01~12 User Data │
                    │  Cookie保活cronjob    │
                    └───────────────────────┘
```

### 轨一（主引擎，90%场景）：Playwright + BrowserClaw

**已有资产**：
- Playwright v1.58.0 双端就绪
- BrowserClaw v0.19.0 双端就绪
- BrowserClaw Bridge Python封装
- 12店User Data目录 + cookie_keeper.py + shop_browser_manager.py + douyin_shop_client.py

**落地流程**：
1. 主人做一遍操作 → `playwright codegen [URL]` 录制 → 导出Python代码
2. 我参数化代码（死数据改成入参）
3. 写MCP Server，将录制动作注册为MCP Tool
4. 以后主人说"上架SKU A1到12店" → 我调MCP Tool → 毫秒级执行

### 轨二（副引擎，10%场景）：Ui.Vision + CLI

**适用场景**：GeeTest验证码、Canvas图表、极强防爬页面、非标准DOM

**落地流程**：
1. 3号Windows Chrome安装Ui.Vision扩展（Chrome Web Store）
2. 录制含视觉锚定的宏（XClick/XType），命名如 `Shop_Login_Macro`
3. MCP Server中注册 `trigger_uivision_macro` 命令行调用
4. 调用方式：`ui.vision.exe -macro "Shop_Login_Macro" -var "account=simon"`

**当前状态**：Ui.Vision未安装，需先安装Chrome扩展

### 关键设计决策

1. **执行节点选3号Windows**：浏览器必须headed模式（验证码需人工），12店User Data已在3号
2. **MCP Server部署在1号Linux**：Hermes在Linux运行，通过SSH/WinRM调度3号Windows的Playwright
3. **不造新轮子**：cookie_keeper.py / shop_browser_manager.py / douyin_shop_client.py 已写好，直接用
4. **影刀放弃**：无安装、无录像、平台绑定，不投入

### 短期落地步骤（按优先级）

| 步骤 | 内容 | 时间 |
|------|------|------|
| 1 | Cookie保活cronjob激活（最紧迫，Cookie快过期） | 30分钟 |
| 2 | 主人做一遍"上架商品"操作，我codegen录制+参数化 | 主人5分钟 |
| 3 | 主人做一遍"提取数据"操作，我录制+参数化 | 主人5分钟 |
| 4 | 写MCP Server，把录制动作注册为Tool | 2小时 |
| 5 | 安装Ui.Vision扩展，录制验证码宏 | 30分钟 |
| 6 | 端到端测试：主人说指令→我自动执行 | 1小时 |

### 现有自动化资产盘点（2026-05-10）

| 组件 | 1号Linux | 3号Windows | 状态 |
|------|----------|------------|------|
| Playwright | v1.58.0 | v1.58.0 | ✅ 双端就绪 |
| BrowserClaw | v0.19.0 (npm) | v0.19.0 (npm) | ✅ 双端就绪 |
| BrowserClaw Bridge | - | .py + .js | ✅ 已部署 |
| Chrome | VNC桌面+CDP9222 | Chrome+Edge | ✅ 双端 |
| Scrapling | v0.4.7 (venv) | - | ✅ Linux就绪 |
| cookie_keeper.py | /home/simon/doudian/ | DouDianBrowsers/ | ✅ 已写 |
| shop_browser_manager.py | - | DouDianBrowsers/ | ✅ 已写 |
| douyin_shop_client.py | - | DouDianBrowsers/ | ✅ 已写 |
| 12店User Data | - | shop_01~12 | ✅ 目录已建 |
| Ui.Vision | ❌ 未安装 | ❌ 未安装 | 需安装Chrome扩展 |

### 已部署组件（2026-05-10 实装）

**3号Windows桌面快捷方式**（G:\Users\Administrator\Desktop\）：

| 快捷方式 | 功能 | 启动方式 |
|----------|------|----------|
| RPA-Record-Login.lnk | Playwright codegen录制抖店登录 | python.exe（有终端） |
| RPA-Record-Shop.lnk | Playwright codegen录制抖店后台操作 | python.exe（有终端） |
| RPA-Record-Custom.lnk | Playwright codegen录制任意网页 | python.exe（有终端） |
| DouDian-CookieKeeper.lnk | 12店Cookie保活交互工具 | python.exe（有终端） |
| RPA-MCP-Server.lnk | 抖店RPA MCP Server | pythonw.exe（无终端） |
| Install-UiVision.html | Ui.Vision安装书签（Chrome Web Store链接） | 浏览器打开 |

**3号Windows录制器脚本**（C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\）：
- `rpa_recorder_login.py` — codegen录制抖店登录，输出到桌面recorded_login.py
- `rpa_recorder_shop.py` — codegen录制抖店后台操作，输出到桌面recorded_shop_action.py
- `rpa_recorder_custom.py` — 交互式输入URL+文件名，通用录制器
- `rpa_cookie_keeper.py` — Cookie保活交互菜单（调用cookie_keeper.py）
- `rpa_mcp_server.py` — 3号本地MCP Server（stdio协议，7个Tool）
- `recordings\` — 录制脚本存放目录

**1号Linux MCP Server**：
- 路径: `~/.hermes/mcp-servers/doudian-rpa/server.py`
- config.yaml注册名: `doudian-rpa`
- 7个Tool: doudian_record_login / doudian_record_action / doudian_execute_script / doudian_cookie_keepalive / doudian_list_recordings / doudian_browser_snapshot / trigger_uivision_macro
- 通过WinRM(HTTPS:5986)调度3号Windows，SSH fallback

**Cookie保活计划任务**：
- 任务名: DouDianCookieKeepAlive
- 频率: 每2天凌晨3:00
- 脚本: cookie_keepalive.bat → cookie_keeper.py check
- 日志: DouDianBrowsers\logs\cookie_keepalive.log

**⚠️ 待主人手动完成**：双击桌面Install-UiVision.html → 安装Ui.Vision Chrome扩展

## 三层数据采集体系（2026-05-10 架构决策）

**核心原则：每日定时采集建库，第二天根据数据做运营决策。不是运营时才采！**

主人明确指出：店铺运营需要的商品管理、违规管理、订单管理、售后情况等数据，必须每天定时采集存入数据库，运营时直接查库而非实时采集。

### 第一层：抖店官方后台（只有这里有，不可替代）
- **违规管理**：违规记录、处罚通知、申诉状态
- **店铺管理**：体验分、店铺状态、子账号管理
- **售后工单**：消费者投诉、售后处理进度
- **电商罗盘**：经营概览、流量数据、成交分析
- **订单管理**：订单列表、发货状态（但采集效率低，推荐走小猪）

**采集方式**：CDP操控已登录的Chrome，导航到各页面提取数据。关键技巧：
- `Runtime.evaluate` + `awaitPromise: True` 可执行async JS（如fetch API调用）
- 先`Network.enable`再刷新页面，可拦截SPA的XHR请求获取真实API端点
- 抖店后台是React SPA，API路径不是简单的`/api/xxx`，需要从浏览器内fetch或拦截网络请求获取

### 第二层：小猪编辑器（效率最高，商品/订单数据首选）
- **商品数据**：整店商品列表、价格、库存、销量（一键导出）
- **订单数据**：批量订单导出
- **上架管理**：批量上架/下架
- **商品编辑**：批量修改标题/价格/详情
- **违规自动删除**：`/c/batchDelItem/manage?miniType=2`

**主人原话**："抖店的商品数据不要在官方后台拿，又慢又卡。小猪编辑器是第三方服务商，有整店数据下载。真正的运营是在小猪里。"

**采集方式**：BrowserClaw操控小猪管理器页面，或直接调用小猪内部API（待研究）

### 第三层：抖店开放平台API（自动化最强，需申请）
- 订单API：`/order/list`, `/order/detail`
- 商品API：`/product/list`, `/product/detail`
- 售后API：`/afterSale/list`
- 物流API：`/logistics/*`
- 需要申请App Key和Secret（https://op.jinritemai.com/docs/api-docs/）

**采集方式**：REST API调用，最稳定可靠，但需要开发者认证

### 数据库设计（待建）
```
/mnt/hdd/doudian_data/
├── shop_db.json          # 店铺基础信息（名称、ID、体验分、状态）
├── daily/                # 每日快照
│   ├── 2026-05-10/
│   │   ├── orders.json   # 订单数据
│   │   ├── products.json # 商品数据
│   │   ├── violations.json # 违规记录
│   │   └── after_sale.json # 售后数据
│   └── ...
└── metrics/              # 聚合指标
    ├── shop_health.json  # 店铺健康度
    └── trends.json       # 趋势数据
```

### CDP数据提取技巧（实测有效）
```python
# 1. async JS执行（支持fetch等异步操作）
r = cdp_call("Runtime.evaluate", {
    "expression": "(async function() { var r = await fetch('/api/xxx'); return await r.text(); })()",
    "returnByValue": True,
    "awaitPromise": True  # 关键！否则async函数返回Promise对象
})

# 2. 拦截网络请求获取真实API端点
cdp_call("Network.enable")
cdp_call("Page.navigate", {"url": target_url})
time.sleep(8)
# 在ws.recv()循环中捕获 Network.requestWillBeSent 事件

# 3. 页面文本提取（SPA渲染后）
text = evaluate("document.body.innerText.substring(0, 3000)")

# 4. 特定元素提取（如店铺名）
shop_name = evaluate("""
    var els = document.querySelectorAll('[class*="shopName"], [class*="shop-name"]');
    for (var i = 0; i < els.length; i++) {
        var t = els[i].textContent.trim();
        if (t.length > 2 && t.length < 50) return t;
    }
    return '';
""")
```

### ⚠️ 采集原则（主人纠正）
**不要等主人教你怎么采集！** 主人原话："这些应该是你去查信息，也不是我告诉你，网上这些教程一堆一堆的。你要去查相关的，然后结合抖音官方大学里面那些教程，告诉我们怎么运营的，你要根据这些来调整策略，看采集哪些数据。"

正确做法：
1. 主动搜索抖店运营需要哪些数据指标
2. 查看抖店学习中心知识库（已有ChromaDB）了解运营规范
3. 研究小猪编辑器和开放平台API的能力
4. 设计采集方案并执行，不是等主人指导

### CDP采集实测陷阱
- **Network拦截抓不到SPA的API请求**：Network.enable后再Page.navigate，收到的Network.requestWillBeSent事件几乎为空。原因：SPA的XHR在CDP监听前就发了，或请求被Service Worker拦截
- **直接fetch API路径不对**：抖店后台API不是简单的/api/order/list，返回404或HTML页面。真实API路径需要从浏览器内拦截或逆向
- **可行的采集方式**：直接提取页面DOM文本（document.body.innerText），或用浏览器内fetch调用（需要先找到正确的API端点）

## 抖店开放平台登录 (op.jinritemai.com/login)

### 主账号信息
- **开发者主账号**: sun66322@163.com（主人的一般网站/开发平台账号，非店铺账号）
- **密码**: 与店铺密码相同（Yxh6557259）
- **用途**: 抖店开放平台开发者认证、API申请等
- **当前状态**: 已登录成功，进入企业认证步骤（需营业执照等材料）

### 页面结构
- 有"手机登录"和"邮箱登录"两个tab
- 邮箱登录表单：
  - 邮箱: input[name="email"] placeholder="请输入邮箱"
  - 密码: input[name="password"] type="password"
  - 验证码: input[name="captcha"] — 初始hidden（class含ac-hide），登录失败多次后显示
- 协议checkbox: div.account-center-agreement-check — 非原生checkbox，是div模拟！点击后class加"checked"
- 登录按钮: 文本"登录"
- 未注册邮箱登录成功后自动注册开发者账号

### 操作序列
```python
# 1. 切换到邮箱登录tab
evaluate("""(function() {
    var tabs = document.querySelectorAll('div, span, a, button');
    for (var i = 0; i < tabs.length; i++) {
        if (tabs[i].textContent.trim() === '邮箱登录') { tabs[i].click(); return; }
    }
})()""")

# 2. 填写邮箱密码（React SPA必须用nativeInputValueSetter）
evaluate("""(function() {
    var setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
    var email = document.querySelector('input[name="email"]');
    setter.call(email, 'sundoudian00@163.com');
    email.dispatchEvent(new Event('input', { bubbles: true }));
    email.dispatchEvent(new Event('change', { bubbles: true }));
    var pwd = document.querySelector('input[name="password"]');
    setter.call(pwd, 'Yxh6557259');
    pwd.dispatchEvent(new Event('input', { bubbles: true }));
    pwd.dispatchEvent(new Event('change', { bubbles: true }));
})()""")

# 3. 勾选协议（div模拟checkbox，不是input[type=checkbox]！）
evaluate("document.querySelector('.account-center-agreement-check').click()")
# 验证：class应包含"checked"

# 4. 点击登录
evaluate("""(function() {
    var btns = document.querySelectorAll('button, div[role="button"]');
    for (var i = 0; i < btns.length; i++) {
        if (btns[i].textContent.trim() === '登录') { btns[i].click(); return; }
    }
})()""")

# 5. 滑块验证码 → 转人工（POST http://127.0.0.1:8091/captcha-alert）
```

### 开发者入驻流程
1. 注册开发者账号（手机号+验证码，或邮箱登录自动注册）
2. 选择业务身份：自研商家服务 / 应用软件服务商 / 商家运营服务商
3. 进入解决方案中心 → 点击"立即接入"（品牌商家自研方案）
4. 平台入驻流程（0/5 → 5/5）：
   - 邮箱设置（已完成）
   - 企业认证（需营业执照照片+公司名称+统一社会信用代码+法人信息）
   - 认证审核（1~3个工作日）
   - 账户开通
   - 开户成功
5. 应用创建（0/3）→ 应用开发（0/10）→ 基础配置（0/4）→ 场景对接（0/6）→ 应用上线（0/2）
6. 总计20个任务，预计完成时间30天

**关键发现**：
- sun66322@163.com 邮箱验证已完成，停在"企业认证"步骤
- 企业认证需要：营业执照照片、公司名称、统一社会信用代码（18位）、主体类型、有效期、经营地址、客服电话、法人身份证件+姓名+身份证号+有效期
- 认证审核1~3个工作日

文档：https://op.jinritemai.com/docs/guide-docs/132/15

## 反检测技术路线研究

详见 `references/stealth-browser-research.md` — ocbot/CloakBrowser/源码级补丁 vs JS注入方案的对比、可行性和改进方向。

## 小猪管理器授权流程（已验证）

### 授权页URL
```
https://fuwu.jinritemai.com/authorize?service_id=21236&loginType=1
```

### 授权步骤
1. 登录抖店后台 → 企业选择 → 抖店工作台
2. 导航到授权页URL
3. **勾选协议checkbox**：`input.auxo-checkbox-input`（不勾选则确认按钮无效）
4. **点击确认授权**：`button.okButton--as2q6`
5. 跳转到小猪管理器：`https://xiaozhu.huanhou.cn/c?checkExpire=true`

### 小猪管理器页面结构
- **顶部导航**：12个店铺快速切换，每个链接格式 `/c/duo-dian-login?shopId=XXXX`
- **左侧菜单**：商品搬家/抓搬、商品同步、商品刷新、商品云控、1688搬家、库存修改、店铺管家、批量删除/下架/修改 等
- **授权到期日**：2027-01-15
- **AUTH_STATUS**：hidden input，值为负数

### 12个店铺shopId映射表
| # | 店铺名 | shopId |
|---|--------|--------|
| 1 | 江西乐群云家居有限公司专卖店 | 188218891 |
| 2 | 江西乐群家居旗舰店 | 272229118 |
| 3 | 江西乐群业家居旗舰店 | 259936672 |
| 4 | 福建诚发电子商务有限公司专卖店 | 241226187 |
| 5 | 江西志诚发家居专卖店 | 241927354 |
| 6 | 乐群家居旗舰店 | 259982822 |
| 7 | 元乐群云家居专卖店 | 233924096 |
| 8 | 江西乐群云家居有限公司368专卖店 | 229615864 |
| 9 | 江西乐诚发家居专卖店 | 229607299 |
| 10 | 乐群商贸店 | 216391341 |
| 11 | CAIDAY KESHY商贸家居专卖店 | 16117273 |
| 12 | 更多(需升级) | — |

### 小猪管理器关键功能URL
- 商品搬家: `/c/shopCopy/newShoplist`
- 抓搬: `/c/shopCopy/localItemList/{shopId}?count=10`
- 商品同步: `/c/shopCopy/tongbu/{shopId}?count=10`
- 商品刷新: `/c/shopCopy/refreshItemList/{shopId}?count=10`
- 商品云控: `/c/batchCreateYunKu/kulist`
- 1688搬家: `/c/open1688CopyItem/itemList`
- 库存修改: `/c/batchStock/quickForm`
- 店铺管家: `/c/duodianTrust/list`
- 批量删除/下架/修改: `/c/combainSearch/index`
- 违规自动删除: `/c/batchDelItem/manage?miniType=2`

## 快速登录流程（schtasks /IT方案，Session 1可见）

**场景**：Cookie过期需要重新登录，验证码需要人工在RDP桌面操作。

### 步骤1：为每个店铺打开独立的Edge窗口（Session 1可见）

```bash
# 创建计划任务（/IT确保在交互式会话运行，RDP桌面可见）
ssh Administrator@192.168.0.107 'schtasks /create /tn OpenShop01 /tr "cmd /c start msedge --user-data-dir=C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\shop_01\User\ Data https://fxg.jinritemai.com/login/common" /sc once /st 00:00 /ru Administrator /rp Herm3s_W1nRM_2026! /f /it'

# 运行
ssh Administrator@192.168.0.107 "schtasks /run /tn OpenShop01"

# 验证Edge在Session 1启动
ssh Administrator@192.168.0.107 "wmic process where \"name='msedge.exe' and sessionid=1\" get processid 2>&1" | grep -E "[0-9]"
```

**关键**：`schtasks /IT` 是唯一可靠让Edge出现在Session 1（RDP可见）的方式。PowerShell `Start-Process` 和 `cmd /c start` 从SSH执行都在Session 0。

### 步骤2：用户在RDP桌面手动登录

用户在弹出的Edge窗口中：
1. 点击"邮箱登录"switch
2. 填写邮箱密码
3. 勾选协议
4. 点登录
5. 拖动GeeTest滑块验证码
6. 选择"抖店工作台"（企业选择页）

### 步骤3：保存Cookie

```python
# 通过BrowserClaw连接CDP保存Cookie
import sys
sys.path.insert(0, r'C:\Users\Administrator\AppData\Roaming\DouDianBrowsers')
from browserclaw_bridge import BrowserClawBridge

bc = BrowserClawBridge()
bc.connect(cdp_url='http://127.0.0.1:9224')
# 导航到后台确认登录状态
bc.navigate('https://fxg.jinritemai.com/ffa/mshop/homepage/index', wait_ms=3000)
# 保存Cookie（通过Playwright CDP）
# 注意：BrowserClaw没有直接保存Cookie的API，需要用Playwright
bc.exit()
```

或直接用Playwright CDP：
```python
from playwright.async_api import async_playwright
pw = await async_playwright().start()
browser = await pw.chromium.connect_over_cdp("http://127.0.0.1:9224")
ctx = browser.contexts[0]
await ctx.storage_state(path=r"C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\shop_XX\state.json")
await pw.stop()
```

### 步骤4：逐店重复

为每个店铺重复步骤1-3，使用不同的shop_XX目录和计划任务名。

## 陷阱
- **Cookie保存没用！必须用独立User Data目录** — 主人明确指出"光是保存Cookie是没有效果的，最好是一个账户新建一个配置文件，然后以后每次都从一个配置文件里面登"。Chrome的Cookie是加密绑定的，导出/导入不可靠。独立User Data目录（Profile）才是持久化登录态的唯一可靠方式。
- playwright-stealth v2.0.3 API: `Stealth().apply_stealth_async(ctx)`, 不是`stealth_async(page)`, 不是`stealth.apply(page)`
- MiniMax API base_url: `https://api.minimaxi.com/v1` (注意是minimax**i**)
- SingletonLock: 必须用独立User Data目录，共享根目录会崩溃
- browser-use Agent不接受外部BrowserContext，不要尝试传入
- 抖店登录URL: `https://fxg.jinritemai.com/login/common`（不是`/author/login/account`）
- GeeTest验证码: headless自动化极难，推荐RDP手动完成
- Playwright MCP截图超时: 用`browser_snapshot`(DOM YAML)替代`browser_take_screenshot`(base64)
- mcp.json语法: JSON缺少逗号会导致Bridge无法加载任何MCP server（`mcp_servers`为空）
- **evaluate().click()不触发React事件！** 必须用Playwright locator.click()操作React组件
- **Session 0不可见浏览器！** schtasks默认在Session 0运行，Edge窗口不可见。必须用schtasks /IT或PowerShell Start-Process在Console会话启动
- **CDP僵尸连接**：豆包页面上点击复制按钮后CDP WebSocket会卡死，所有后续命令超时。避免用复制按钮，改用evaluate提取markdown-body的innerText
- **豆包输入框是contenteditable div**：不是textarea！必须用`document.execCommand('insertText')`输入，不能用`el.value=`
- **豆包回复在markdown-body中**：`[class*="markdown-body"]`最后一个可见元素，不是message-content
- **不要自动重启Chrome**：重启=丢失登录态，ensure_chrome只警告不重启
- **企业选择页**：sundoudian10@163.com登录后有企业选择页，必须点击第一个roleItem（抖店工作台），不能点第二个（企业工作台）
- **CDP端口只监听localhost**：从1号Linux无法直接curl 9224端口，必须SSH到3号内部访问
- **小猪授权页必须先勾选checkbox**：不勾选协议checkbox，确认授权按钮点击无效
- **登录页邮箱switch**：class=`account-center-switch-button switch-switch false email`，不是"邮箱登录"tab
- **Windows GBK编码**：Python print中文到文件会UnicodeEncodeError，用safe_print或encode('ascii','replace')
- **Edge启动方式**：SSH的`cmd /c start`无法启动GUI（Session 0隔离）。必须用WMI `Invoke-WmiMethod Win32_Process Create` 或schtasks /IT在Console会话启动
- **登录页邮箱switch**：class=`account-center-switch-button switch-switch false email`，不是"邮箱登录"tab。登录页默认是手机验证码模式
- **小猪授权页必须先勾选checkbox**：`input.auxo-checkbox-input`，不勾选则确认授权按钮点击无效
- **Windows GBK编码**：Python print中文到文件会UnicodeEncodeError，用safe_print或encode('ascii','replace')。subprocess的text=True也会GBK解码失败，改用capture_output=True+bytes手动decode('utf-8',errors='replace')
- **evaluate填写表单比Playwright fill更可靠**：中文placeholder在SSH远程执行时编码可能出问题，用evaluate+dispatchEvent更稳
- **Cookie有效期短**：shop_02的Cookie约3天过期（5月7日登录→5月10日过期），保活频率需<=48小时
- **schtasks /IT是唯一可靠的Session 1启动方式**：PowerShell Start-Process从SSH执行也在Session 0！只有schtasks /IT能让Edge出现在RDP桌面。实测Session 1进程数从12增到31，确认生效
- **BrowserClaw evaluate陷阱**：`bc._call('evaluate', expr="...")` 的参数名是`expr`（关键字参数），且只支持单表达式，不能用`return`语句或复杂对象（返回undefined）。检测DOM状态用Playwright CDP的`page.evaluate()`更可靠
- **BrowserClaw没有tab切换API**：`activate_page`等action不存在，只能操作当前活跃tab
- **9224端口Edge是Session 0的常驻Edge**：由NSSM服务启动，验证码弹窗不可见。需要登录时必须另外启动Session 1的Edge
- **Windows GBK编码崩溃**：Python脚本中print含emoji（如⚠️）会UnicodeEncodeError，必须用纯ASCII或safe_print
- **Chrome弹窗阻断自动化**：抖店后台触发3种Chrome弹窗（通知权限/页面恢复/外部程序启动），必须用`--disable-notifications --disable-session-crashed-bubble --disable-external-intent-requests`启动参数禁用
- **1号Linux无DISPLAY时Chrome启动失败**：默认环境无DISPLAY变量，Chrome不加`--headless=new`也不设`DISPLAY=:1`会启动失败（CDP端口无响应，curl返回空）。必须二选一：headless模式或设DISPLAY=:1
- **登录前必须先检查User Data目录是否有内容**：空的User Data目录说明从未成功登录过，直接用CDP/Playwright连接会失败。先用`browser_snapshot`确认页面状态。
- **sundoudian00@163.com是独立账号**：不在cookie_keeper.py配置里，必须单独处理。这个账号是主人专用账号，shop_01的User Data目前为空。

## 参考文档
- [CDP登录+小猪授权完整流程](references/cdp-login-xiaozhu-auth.md) — 踩坑历程、选择器、shopId映射表、GBK编码问题
- [抖店登录Playwright MCP操控](references/doudian-login-playwright-mcp.md) — 登录页DOM结构、MCP API调用序列、GeeTest验证码处理方案
- [抖音视频下载器关键技术](references/douyin-video-downloader.md) — aweme/detail API的a_bogus签名算法、Cookie格式、短链接解析
- [小猪管理器授权流程](references/xiaozhu-authorization-flow.md) — 授权步骤、页面结构、12店shopId映射、功能URL、邮箱切换陷阱、Windows远程启动GUI、GBK编码修复
- [抖店数据采集数据库](references/data-collector-db.md) — 数据库表结构、采集URL、查询命令、当前状态
- [Cookie保活巡检DeepSeek审查](references/cookie-keeper-review.md) — cookie_keeper.py v1.0的5🔴+6🟡漏洞详细记录、修复方向、Playwright storageState借鉴
- [飞鸽客服自动回复方案研究](references/feige-auto-reply-research.md) — DyServer替代方案评估、飞鸽API现状（无公开消息发送API）、Playwright自动化方案设计、资源消耗对比
- [Session 0登录调试](references/session0-login-debug.md) — schtasks /IT方案验证、Start-Process失败记录、BrowserClaw evaluate陷阱、多账号信息
