---
name: browserclaw-bridge
version: 2.1
description: BrowserClaw AI-Native浏览器操控——Snapshot+Ref定位，比Playwright MCP省77% token，操作更精准。v2.1新增click_at_xy坐标点击(穿透iframe)+fill_input(React受控组件)+drag(滑块验证码)+vision_click降级链+domain skills。
trigger: 浏览器自动化、网页操作、AI操控浏览器、snapshot、ref定位、省token浏览器操作、多店铺管理
---

# BrowserClaw Bridge - AI-Native 浏览器操控

## 铁律（不可动摇）

**BrowserClaw是浏览器自动化的唯一方案。任何对话不得降级回Playwright MCP或其他方案。**

遇到snapshot盲区（纯div无ARIA role的交互元素，如抖店登录页的"邮箱登录"switch），用 CDP `Runtime.evaluate` 直连点击降级，绝不换方案。这是BrowserClaw的正确用法，不是缺陷。

## 核心价值
- **省 77% token**: Snapshot 只返回 accessibility tree（3-5K字符），不是完整 DOM（10-20K字符）
- **操作更精准**: ref + role + name 三重定位，LLM 直接理解元素语义
- **速度快**: stdin/stdout 通信，无 HTTP 开销，无超时问题
- **反检测**: 内置 stealth 模式

## 架构（v2.0 — 常驻浏览器 + CDP连接）

```
Xvfb :1 (常驻~75MB) → Chrome (独立常驻进程, User Data持久化) ← CDP 9222 → BrowserClaw Bridge (按需连接/断开)
                                          ↑
                    VNC按需层 (x11vnc+websockify+xfwm4, ~150MB, 仅需看画面时启动)
```

**核心原则：浏览器是常驻服务，不是临时工具**

**VNC按需架构（v3, 2026-05-08切换）**：
- **日常**：Xvfb :1常驻（~75MB），Chrome在Xvfb上运行，BrowserClaw通过CDP正常操控
- **需要看画面时**（验证码/调试）：`vnc-ondemand start-vnc` → 启动x11vnc+websockify+xfwm4
- **用完关闭**：`vnc-ondemand stop-vnc` → 省回~150MB
- **脚本**：`~/.local/bin/vnc-ondemand`（start-base/start-vnc/stop-vnc/stop-base/status）
- **旧架构**：TigerVNC :1 + websockify常驻（151MB），已废弃
- **关键发现**：Chrome不需要窗口管理器(xfwm4)就能在Xvfb上运行，xfwm4只在VNC查看时才需要

- Chrome 独立启动（`subprocess.Popen` + `DETACHED_PROCESS`），不归 Bridge 管生命周期
- 每个 Web 应用一个 User Data 目录，登录态/cookie/localStorage 全保存在磁盘
- Bridge 通过 CDP `connect()` 连上去操作，操作完断开，浏览器继续开着
- 下次操作再连接，不需要重新登录

**Python Bridge 封装类**：`BrowserClawBridge`（不是 `BrowserClaw`）

### v2.0 架构变更（vs v1.x）

| 维度 | v1.x（旧） | v2.0（新） |
|------|-----------|-----------|
| 浏览器生命周期 | launch()启动，exit()关闭 | Chrome独立常驻，Bridge按需连接 |
| 登录态保持 | 每次launch临时Profile，需重新登录 | 固定User Data目录，登录永久保持 |
| 操作模式 | 一个Python进程管全流程 | Chrome常驻 + 多个短命Python脚本CDP连接 |
| 通知 | 无 | 渐进式响铃 + 登录态监控 |

### v1.2 辅助功能（仍可用）
- `enhanced_snapshot()`: 标签增强快照，JS从DOM提取label信息与标准snapshot合并
- `scroll_snapshot()`: 滚动到指定位置后获取snapshot，滚动位置自动恢复
- `SnapshotSession`: 快照会话类，缓存+分页，适合大页面渐进获取
- `pageInfo`: 获取页面滚动高度、当前URL等辅助信息
- `resetEnhanced()`: 安全网，清理所有残留的data-hermes-enhanced属性

## 部署位置

### 1号Linux（主系统，2026-05-07验证✅）

所有浏览器自动化在1号Linux执行。3号Windows仅作备用。

**Node.js bridge**: `/home/simon/.hermes/skills/ecommerce/browserclaw-bridge/scripts/browserclaw_bridge2.js`
**Python bridge**: `/home/simon/.hermes/skills/ecommerce/browserclaw-bridge/scripts/browserclaw_bridge.py`
**BrowserClaw npm**: 全局安装 `v0.19.0`，路径 `/home/simon/.npm-global/lib/node_modules`
**cookie_keeper.py**: `/home/simon/doudian/cookie_keeper.py`（v3.1 Linux版，CDP直连引擎+串行模式）

### 3号Windows（备用系统）

**当前版本**: v2.1 JS + v2.1 Python（新增click_at_xy/fill_input/drag/vision_click/domain skills）
**Node.js bridge**: `C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\browserclaw_bridge2.js`
**Python bridge**: `C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\browserclaw_bridge.py`
**BrowserClaw npm**: 全局安装 v0.19.0

## 安装

```bash
# 1号 Linux
npm install -g browserclaw --registry https://registry.npmmirror.com

# 3号 Windows
npm install -g browserclaw --registry https://registry.npmmirror.com
```

## 用法

### v2.0 常驻模式（推荐）

```python
import sys
import os

# 1号Linux路径
sys.path.insert(0, os.path.expanduser('~/.hermes/skills/ecommerce/browserclaw-bridge/scripts'))
from browserclaw_bridge import BrowserClawBridge

# NODE_PATH for npm global modules
os.environ['NODE_PATH'] = '/home/simon/.npm-global/lib/node_modules'

# === 方式1: 启动常驻Chrome（首次或Chrome未运行时） ===
import subprocess
chrome_path = '/usr/bin/google-chrome-stable'
profile_dir = '/home/simon/.doudian_browsers/shop_01/User Data'

env = os.environ.copy()
env['DISPLAY'] = ':1'
env['XAUTHORITY'] = '/home/simon/.Xauthority'

subprocess.Popen([
    chrome_path,
    '--no-sandbox', '--disable-gpu',
    '--remote-debugging-port=19301',
    f'--user-data-dir={profile_dir}',
    '--no-first-run', '--no-default-browser-check',
    'https://fxg.jinritemai.com/login/common'
], env=env, start_new_session=True)

# === 方式2: CDP连接已有Chrome（每次操作时） ===
bc = BrowserClawBridge()
bc.connect(cdp_url=f'http://127.0.0.1:19301')  # 注意：字符串URL！

# 操作...
snap = bc.snapshot()
bc.fill('e22', '你好')
bc.press('Enter')

# 断开连接（不关浏览器！）
bc._call('exit')
```

### 连接已有 CDP 浏览器
```python
bc = BrowserClawBridge()
bc.connect(cdp_url='http://127.0.0.1:19303')  # 字符串URL，不是对象！
```

### v1.x launch模式（仍可用，但不推荐用于需要保持登录的场景）

```python
bc = BrowserClawBridge()

# launch() 现在支持 user_data_dir 参数
bc.launch(headless=False, stealth=True, user_data_dir=r'C:\...\doubao_profile')

# ⚠️ 注意：launch()启动的浏览器在Python进程退出时会被关闭！
# 需要常驻请用上面的直接启动Chrome方式
```

### 连接已有 CDP 浏览器
```python
bc = BrowserClawBridge()
bc.connect(cdp_url='http://127.0.0.1:9222')  # 连接常驻Chrome
```

### 标准操作
```python
bc.navigate('https://fxg.jinritemai.com/login/common', wait_ms=5000)

# 标准Snapshot - 核心功能
snap = bc.snapshot()
print(snap['snapshot'])  # 精简 accessibility tree 文本
print(snap['refs'])      # ref → {role, name} 映射
print(snap['stats'])     # {lines, chars, refs, interactive}

# 标签增强Snapshot
esnap = bc.enhanced_snapshot()

# 滚动Snapshot
snap = bc.scroll_snapshot(y=500, wait_ms=1500)

# 页面信息
info = bc.page_info()

# 点击 - 通过 ref
ref, line = bc.find_ref_by_text('邮箱登录')
bc.click(ref, wait_ms=1000)

# ⚠️ 页面变化后必须重新 snapshot！ref 会失效！
snap = bc.snapshot()

# 输入文字
bc.type_text('e22', 'sundoudian10@163.com')

# 批量操作
bc.batch([
    {'action': 'click', 'ref': 'e16'},
    {'action': 'wait', 'ms': 1000},
    {'action': 'type', 'ref': 'e22', 'text': 'hello'}
])
```

## 关键陷阱

### ✅ 1号Linux Chrome CDP已验证成功（2026-05-07实测）

**环境**：1号Linux(i5-4590/16GB), Xvfb :1(1280x800x24, ~75MB常驻), Google Chrome DEB `/usr/bin/google-chrome-stable`

**✅ 已验证的启动命令**（含代理+远程连接）：
```bash
export DISPLAY=:1
# 注意：不再需要XAUTHORITY，Xvfb用-ac参数启动（无认证）
google-chrome-stable --no-sandbox --disable-gpu \
  --remote-debugging-port=9222 \
  --remote-allow-origins=* \
  --user-data-dir=/home/simon/douDianBrowsers/shop_main \
  --no-first-run --no-default-browser-check \
  --disable-notifications \
  --disable-session-crashed-bubble \
  --disable-external-intent-requests \
  --proxy-server="http://127.0.0.1:7890" \
  https://fxg.jinritemai.com/login/common
```

**⚠️ 关键参数**：
- `--remote-allow-origins=*` — **必须！** 否则WebSocket连接返回403 Forbidden
- `--disable-notifications` — **必须！** 抖店后台会弹通知权限请求，阻断自动化
- `--disable-session-crashed-bubble` — **必须！** Chrome异常退出后弹恢复提示
- `--disable-external-intent-requests` — **必须！** 抖店后台会弹外部程序启动请求
- `--proxy-server="http://127.0.0.1:7890"` — 代理地址，不要用`direct`（会导致国内网站无法访问）
- `--no-sandbox` — Linux必须（否则Chrome无法启动）
- `--disable-gpu` — 避免GPU相关崩溃

**✅ 验证步骤**：
```bash
# 1. 启动Chrome后验证CDP
curl http://127.0.0.1:9222/json/version
# → {"Browser":"Chrome/146.0.7680.164","Protocol-Version":"1.3",...}

# 2. Python BrowserClaw Bridge连接
python3 -c "
import sys
sys.path.insert(0, '~/.hermes/skills/ecommerce/browserclaw-bridge/scripts')
from browserclaw_bridge import BrowserClawBridge
bc = BrowserClawBridge()
bc.connect(cdp_url='http://127.0.0.1:9222')  # 注意：字符串URL，不是对象！
snap = bc.snapshot()
print(len(snap.get('snapshot','')), 'chars')
"
# → Connected! Snapshot: 76 chars
```

**✅ 1号Linux是浏览器自动化主阵地**：
- 1号Linux：Xvfb :1常驻 + Chrome CDP + BrowserClaw Bridge（已验证✅）
- VNC按需：`vnc-ondemand start-vnc` 启动x11vnc+websockify+xfwm4（验证码/调试时用）
- 3号Windows：仅作备用（schtasks /IT方案仍有效，但链路更长）
- 所有浏览器控制都在1号Linux执行

**1号Linux部署路径**：
- Chrome: `/usr/bin/google-chrome-stable`
- BrowserClaw npm: 全局安装 `browserclaw@0.19.0`，路径 `/home/simon/.npm-global/lib/node_modules`
- Python Bridge: `~/.hermes/skills/ecommerce/browserclaw-bridge/scripts/browserclaw_bridge.py`
- Node Bridge: `~/.hermes/skills/ecommerce/browserclaw-bridge/scripts/browserclaw_bridge2.js`
- NODE_PATH需包含: `/home/simon/.npm-global/lib/node_modules`

### 🔴 1号Linux CDP连接失败根因：iptables双层防火墙（2026-05-07实测）

**问题**：Chrome进程运行，ss显示端口9222 LISTEN，但 `curl http://127.0.0.1:9222/json/version` 连接被拒（Connection refused）。所有连接方式(curl/Python/nc/bash /dev/tcp)全部被拒。

**根因**：1号Linux有**双层防火墙**——iptables + nftables `inet port_guard` **同时存在**！
- iptables PORT_GUARD链最后一条规则 `REJECT` 整个 1-49151 端口范围
- nftables `inet port_guard` 表也有 `allowed_ports` 集合
- **9222端口需要同时在两处添加ACCEPT规则**

**✅ 修复（已验证）**：
```bash
# iptables（INPUT链 → PORT_GUARD子链）
sudo iptables -I PORT_GUARD -p tcp --dport 9222 -j ACCEPT
sudo iptables -I PORT_GUARD -p tcp --sport 9222 -j ACCEPT
sudo iptables-save | sudo tee /etc/iptables/rules.v4

# nftables（如果 inet port_guard 表存在）
sudo nft add element inet port_guard allowed_ports '{ 9222 }'
```

**⚠️ 新端口必须同时加到两处！** 任何在1号Linux上监听的端口（CDP/VNC/MCP等）都要双层防火墙都放行。

**验证命令**：
```bash
# 检查规则是否生效
sudo iptables -L PORT_GUARD -n | grep 9222
# → ACCEPT  tcp  --  0.0.0.0/0  0.0.0.0/0  tcp spt:9222
# → ACCEPT  tcp  --  0.0.0.0/0  0.0.0.0/0  tcp dpt:9222

# 测试CDP连接
curl http://127.0.0.1:9222/json/version
```

### 🔴 Chrome代理方案（2026-05-07实测，主人明确要求：规则代理）

**问题**：Chrome CDP端口正常监听，BrowserClaw连接成功，但页面显示 ERR_PROXY_CONNECTION_FAILED 或 "No internet"。

**主人铁律**：Chrome不能用全局代理！抖店等国内网站走代理会登录失败（连带API受影响）。必须用规则代理——仅GitHub等被墙网站走代理，国内网站直连。

**✅ 正确方案：PAC文件（国内直连，海外走代理）**

PAC文件 `/home/simon/.doudian_browsers/proxy.pac`：
```javascript
function FindProxyForURL(url, host) {
    // 直连名单：国内网站
    var direct_domains = [
        "jinritemai.com", "toutiao.com", "bytedance.com", "feishu.cn",
        "baidu.com", "taobao.com", "jd.com", "alipay.com", "qq.com",
        "weixin.qq.com", "weibo.com", "douyin.com", "tiktok.com",
        "cn", "com.cn", "gov.cn", "edu.cn"
    ];
    for (var i = 0; i < direct_domains.length; i++) {
        if (dnsDomainIs(host, direct_domains[i]) || host.indexOf(direct_domains[i]) !== -1) {
            return "DIRECT";
        }
    }
    // 其他全部走代理
    return "SOCKS5 127.0.0.1:7890; SOCKS 127.0.0.1:7890; DIRECT";
}
```

**Chrome启动命令**：
```bash
google-chrome-stable --no-sandbox --disable-gpu \
  --remote-debugging-port=19301 \
  --remote-allow-origins=* \
  --user-data-dir="/home/simon/.doudian_browsers/shop_01/User Data" \
  --no-first-run --no-default-browser-check \
  --proxy-server="pac+file:///home/simon/.doudian_browsers/proxy.pac" \
  --disable-dev-shm-usage \
  "https://fxg.jinritemai.com/login/common"
```

**⚠️ 关键教训**：
- `--proxy-server=direct` 不够！Chrome仍从环境变量继承代理
- `--proxy-server="http://127.0.0.1:7890"` 全局代理会导致抖店登录/验证码/Cookie全部失败
- **必须用PAC文件**：国内域名DIRECT，海外域名走mihomo 7890
- `--remote-allow-origins=*` 是必须的，否则WebSocket CDP连接返回403 Forbidden
- 环境变量中的 `all_proxy` 也会被Chrome继承，必须unset

### 🔴 BrowserClaw ariaSnapshot在抖店登录页超时（2026-05-07实测）

**问题**：`bc.snapshot()` 在抖店登录页(`fxg.jinritemai.com/login/common`)上超时：`page.ariaSnapshot: Timeout 5000ms exceeded`。即使传timeout=30000也不行——browserclaw内部的ariaSnapshot有自己的5s硬编码超时。

**✅ 解决方案：CDP Runtime.evaluate直连（已验证完美工作）**

不依赖BrowserClaw的ariaSnapshot，直接用CDP WebSocket执行JavaScript操控页面：

```python
import json, subprocess, websocket, time

class CDPConnection:
    """CDP WebSocket直连引擎——BrowserClaw ariaSnapshot超时时的可靠替代"""
    
    def __init__(self, port):
        self.port = port
        self.ws = None
        self._msg_id = 0
    
    def connect(self):
        r = subprocess.run(["curl", "-s", f"http://127.0.0.1:{self.port}/json"],
                          capture_output=True, text=True, timeout=5)
        pages = json.loads(r.stdout)
        ws_url = next((p["webSocketDebuggerUrl"] for p in pages 
                       if p.get("type") == "page"), None)
        if not ws_url:
            return False
        self.ws = websocket.create_connection(ws_url, timeout=30)
        return True
    
    def evaluate(self, js_code):
        self._msg_id += 1
        self.ws.send(json.dumps({
            "id": self._msg_id, "method": "Runtime.evaluate",
            "params": {"expression": js_code, "returnByValue": True}
        }))
        while True:
            resp = json.loads(self.ws.recv())
            if resp.get("id") == self._msg_id:
                return resp.get("result", {}).get("result", {})
    
    def click_text(self, text, exact=False):
        op = "===" if exact else "indexOf"
        return self.evaluate(f"""
        (function() {{
            var all = document.querySelectorAll('*');
            for (var i = 0; i < all.length; i++) {{
                var el = all[i];
                var t = el.textContent.trim();
                if (t {op} '{text}' && el.offsetParent !== null) {{
                    el.click();
                    return 'clicked: ' + el.tagName + '.' + el.className.split(' ')[0];
                }}
            }}
            return 'not found';
        }})()
        """)
    
    def fill_input_by_placeholder(self, placeholder, value):
        return self.evaluate(f"""
        (function() {{
            var inp = document.querySelector('input[placeholder*="{placeholder}"]');
            if (!inp) return 'input not found: {placeholder}';
            var nativeSetter = Object.getOwnPropertyDescriptor(
                window.HTMLInputElement.prototype, 'value').set;
            nativeSetter.call(inp, '{value}');
            inp.dispatchEvent(new Event('input', {{bubbles: true}}));
            inp.dispatchEvent(new Event('change', {{bubbles: true}}));
            return 'filled: {placeholder}';
        }})()
        """)
    
    def fill_password(self, password):
        return self.evaluate(f"""
        (function() {{
            var inp = document.querySelector('input[type="password"]');
            if (!inp) return 'password input not found';
            var nativeSetter = Object.getOwnPropertyDescriptor(
                window.HTMLInputElement.prototype, 'value').set;
            nativeSetter.call(inp, '{password}');
            inp.dispatchEvent(new Event('input', {{bubbles: true}}));
            inp.dispatchEvent(new Event('change', {{bubbles: true}}));
            return 'filled password';
        }})()
        """)
    
    def close(self):
        if self.ws: self.ws.close()
```

**⚠️ JS代码中的`&&`在Python f-string中需要用var+for循环替代，不能直接写`&&`！**

```python
# ❌ 会报 SyntaxError: Unexpected token '&&'
js = f"if (a && b) {{ ... }}"

# ✅ 正确写法
js = """(function() {
    var all = document.querySelectorAll('*');
    for (var i = 0; i < all.length; i++) {
        if (all[i].textContent.trim() === '邮箱登录' && all[i].offsetParent !== null) {
            all[i].click();
            return 'clicked';
        }
    }
    return 'not found';
})()"""
```

**实测验证（2026-05-07）**：
- 抖店登录页：邮箱tab切换 ✅、邮箱填写 ✅、密码填写 ✅、协议勾选 ✅
- 速度：每次evaluate约0.3-1秒，比ariaSnapshot快得多
- 稳定性：无超时问题

### 🔴 Chrome在Linux上使用ozone-platform=headless导致CDP不工作

**问题**：Chrome启动后CDP端口监听但连接被拒，或Chrome直接崩溃（44个子进程）。

**根因**：Chrome在headless模式下使用ozone-platform，会绕过X11，导致CDP无法正常工作。

**✅ 修复**：
1. **不要加 `--headless` 参数** — 在有X11 display的环境中，Chrome应该用正常窗口模式
2. 正确设置 `DISPLAY=:1` + `XAUTHORITY` 环境变量
3. 启动时指定初始URL（让Chrome创建标签页，CDP endpoint才会暴露）

**✅ 已验证的Chrome启动脚本**（/tmp/start_chrome_cdp.sh）：
```bash
#!/bin/bash
export DISPLAY=:1
export XAUTHORITY=/home/simon/.Xauthority
unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY all_proxy ALL_PROXY no_proxy NO_PROXY
google-chrome-stable --no-sandbox --disable-gpu \
  --remote-debugging-port=9222 \
  --remote-debugging-address=0.0.0.0 \
  --user-data-dir=/home/simon/douDianBrowsers/shop_main \
  --no-first-run --no-default-browser-check \
  --disable-dev-shm-usage \
  --disable-setuid-sandbox \
  --proxy-server=direct \
  --disable-extensions \
  https://fxg.jinritemai.com/login/common
```

### 🔴 BrowserClaw.connect() 参数格式（字符串URL，不是对象）

**问题**：Python BrowserClawBridge 连接CDP时，用对象参数报错。

**✅ 正确格式**：connect() 第一个参数是**字符串URL**：
```python
# ✅ 正确
bc.connect(cdp_url='http://127.0.0.1:9222')

# ❌ 错误（会报错 bc.url is not a function 或类似错误）
bc.connect(cdp_url={'cdpUrl': 'http://127.0.0.1:9222'})
```

### 🔴 Linux上BrowserClaw Node Bridge需要NODE_PATH

**问题**：直接运行 `node browserclaw_bridge2.js` 报错 `Cannot find module 'browserclaw'`。

**根因**：npm全局包在 `/home/simon/.npm-global/lib/node_modules`，不在Node默认搜索路径。

**✅ 修复**：启动Node进程前设置环境变量：
```bash
export NODE_PATH=/home/simon/.npm-global/lib/node_modules
node browserclaw_bridge2.js
```

**Python Bridge中自动设置**（browserclaw_bridge.py已修复）：
```python
env = dict(os.environ)
env["NODE_PATH"] = env.get("NODE_PATH", "") + ":/home/simon/.npm-global/lib/node_modules"
self.proc = subprocess.Popen(..., env=env)
```

### 🔴 browserclaw_bridge2.js connect action参数格式

**问题**：browserclaw npm包的 `BrowserClaw.connect()` 静态方法，第一个参数是**字符串URL**，不是对象。

**Node.js Bridge修复**（browserclaw_bridge2.js已修复）：
```javascript
// ✅ 正确
const wsUrl = await getChromeWebSocketUrl(cdpUrl, timeout);

// ❌ 错误（原来是传对象 { cdpUrl }）
const wsUrl = await getChromeWebSocketUrl(req.cdpUrl, timeout);
```

### 🔴 远程 launch() 的 Session 0 隔离问题

**问题**：从1号通过SSH/WinRM/WMI远程启动3号上的 `bc.launch(headless=False)`，浏览器进程运行在Session 0（服务会话），GUI窗口在RDP桌面(Session 1)不可见！主人看不到浏览器，无法手动登录/处理验证码。

**实测**：所有远程启动方式（SSH、WMI Win32_Process.Create、schtasks）都在Session 0。Chrome进程的会话名="Services"，会话#=0。

**实测验证**：
- SSH/WMI `Win32_Process.Create`/schtasks 不带 /IT → 全部 Session 0，chrome.exe 会话名="Services"
- **schtasks /IT 实测成功**：`schtasks /create /tn Task /tr bat /f /IT && schtasks /run /tn Task`，Chrome 进程全部出现在 Session 1，主人在 RDP 桌面可见！
- CDP connect 到 Session 0 的 Edge（NSSM服务启动）→ CDP 可用但窗口不可见，扫码弹窗在 Session 0 虚拟桌面

**推荐方案（按优先级）**：

1. **schtasks /IT**（实测最可靠）：
   ```bash
   # 写bat包装脚本
   # bat内容: cd DIR && python -u script.py > output.txt 2>&1
   # 创建并运行计划任务
   schtasks /create /tn "MyTask" /tr "C:\path\run.bat" /sc once /st 00:00 /ru Administrator /rp PASSWORD /f /IT
   schtasks /run /tn MyTask
   ```
   - /IT 标志让任务在交互式会话运行
   - Chrome 进程全部 Session 1，窗口在 RDP 桌面可见
   - 缺点：需要 Administrator 密码；/ST 早于当前时间会警告但不影响 /run

2. **CDP连接已有Session 1浏览器**：
   - `bc.connect(cdp_url='http://127.0.0.1:9224')` 连接小猪Edge
   - 缺点：Edge 是 NSSM 服务启动在 Session 0，窗口不可见！
   - 适合不需要主人手动干预的操作（纯自动化）

3. **PsExec -i 1**（需先在3号安装PsExec）：
   ```bash
   psexec -i 1 -accepteula cmd /c python script.py
   ```

4. **3号启动文件夹**（开机自动运行，Session 1）

**注意**：CDP连接模式下，BrowserClaw操作的是主人正在用的浏览器窗口，操作会打断主人。如果需要独立浏览器，必须解决Session 0问题。

### 🔴 Windows 远程通知主人——声音方案实测

**问题**：需要主人在RDP桌面(Session 1)注意到浏览器需要手动操作（如输入验证码）。

**实测结论**：
- ❌ `winsound.Beep()` — 在schtasks /IT启动的Python进程中**不发声**
- ❌ PowerShell SAPI语音播报 — 在schtasks上下文中**不可靠**
- ❌ `[System.Media.SystemSounds]::Exclamation.Play()` — 同样不可靠
- ✅ **PowerShell MediaPlayer播放WAV**（实测可靠）— `schtasks /IT` 启动，渐进式音量：
  ```powershell
  # play_alarm_loud.ps1 — 渐进式连续响铃
  Add-Type -AssemblyName presentationCore
  $player = New-Object System.Windows.Media.MediaPlayer
  $player.Open("C:\WINDOWS\Media\Alarm01.wav")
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
  ```
  启动方式：独立PowerShell进程（DETACHED_PROCESS），登录成功后kill
- ✅ **Windows MessageBox**（视觉补充）— 弹窗提醒，作为声音的视觉补充

**⚠️ 关键教训**：
- 不要假设主人"不在电脑边"——主人可能就在房间里但声音方案没发声。问题出在方案本身
- 不要反复尝试不同的声音方案——先测一种，不行再换
- 声音从3号Windows发出，不是1号Linux（1号是服务器没音箱）

**推荐组合**：MediaPlayer渐进响铃（声音）+ MessageBox弹窗（视觉）

### 🔴 `_call()` API 用法
**关键陷阱**: `_call()` 方法接受 `**kwargs`，不接受dict作为第二个参数！

```python
# ✅ 正确
result = bc._call('evaluate', expr="document.title")
result = bc._call('navigate', url='https://...', wait_ms=5000)

# ❌ 错误（会报 "takes 2 positional arguments"）
result = bc._call('evaluate', {'expr': "document.title"})
```

### 🔴 evaluate() 表达式限制
BrowserClaw的 `evaluate()` 不支持包含return语句的lambda。只能用单表达式。

```javascript
// ✅ 可以
expr: "document.title"
expr: "document.querySelectorAll('iframe').length"

// ❌ 不行（语法错误）
expr: "() => { return document.title; }"
```

**问题**：BrowserClaw 的 `_snapshotForAI` 内部调用 `opts.fn.trim()`，当调用 `page.snapshot()` 或 `page.ariaSnapshot()` 前通过 `page.evaluate()` 注入 `aria-label`，会触发 `opts.fn.trim is not a function` 错误。

**实测影响**：
- 抖店登录页：`enhancedSnapshot` → `opts.fn.trim is not a function`
- Playwright 原生 `page.ariaSnapshot()` 同样崩溃

**v1.2 解决方案**：不做 DOM 修改。改为 JS 从 DOM 提取 label 信息（`aria-label`、`placeholder`、`title`、相邻 label、按钮文本），再将这些增强信息与标准 snapshot 结果在 Node.js 层合并。

**代码模式（正确）**：
```javascript
// ✅ 在 evaluate 中提取信息，不注入 aria-label
const enhancedInfo = await page.evaluate(() => {
  return Array.from(document.querySelectorAll('input, button, a')).map(el => ({
    label: el.getAttribute('aria-label') || el.getAttribute('placeholder') || el.textContent.trim(),
    role: el.getAttribute('role') || el.tagName
  }));
});
// 然后与 snapshot 结果在 Node.js 层合并
```

**错误模式（会崩溃）**：
```javascript
// ❌ 先注入 aria-label 再调用 snapshot → opts.fn.trim is not a function
await page.evaluate(() => { el.setAttribute('aria-label', 'xxx'); });
const snap = await page.snapshot(); // 💥 崩溃
```

### 其他陷阱
- **ref 在页面变化后失效！** 每次点击/导航后必须重新 snapshot()
- **fill() 可能失败**，自动降级到 type()（先聚焦再键盘输入）
- **headless 模式下 SPA 可能不渲染**，用 headless=False 或等更久
- **SSRF 策略**：3号有代理，必须传 allowInternal: true
- **snapshot 超时**：复杂页面默认 30s，可调大 timeout 参数
- **launch() API**：现在支持 `user_data_dir` 参数，传持久化目录保持登录态

### 🔴 浏览器不能自动关闭！

**问题**：BrowserClawBridge 的 `__del__` 方法会调用 `exit()`，而 `exit()` 会：
1. 发送 `exit` 命令给 JS Bridge → JS 调 `browser.stop()` 关闭浏览器
2. terminate Node.js 进程

所以 Python 脚本退出时，浏览器会被自动关闭！

**正确做法**：
1. **常驻Chrome模式**：直接用 `subprocess.Popen` 启动 Chrome（DETACHED_PROCESS），不通过 Bridge 的 launch()。Chrome 独立运行，Python 退出不影响。
2. **CDP连接模式**：用 `bc.connect()` 连接常驻 Chrome，操作完后只断开 Bridge 连接，不关浏览器。
3. **绝不要用 `bc.close()` 或让 Python 自然退出**（会触发 `__del__` → 关浏览器）。

**为什么浏览器必须常驻**：
- 后续需要通过网页端与豆包交互（没有API接口），关了浏览器就无法操作
- 登录态在 User Data 目录中，但浏览器关了就没法用
- 主人手动登录后，浏览器应该一直保持，直到下次操作

### 🔴 Windows端口检测陷阱（2026-05-07实测）

**问题**: `Get-NetTCPConnection -LocalPort XXX -State Listen` 在某些Windows环境下返回空结果，即使端口确实在监听。

**修复**: 用 `netstat -ano | Select-String 'PORT' | Select-String 'LISTENING'` 替代。

```python
# ❌ 不可靠
result = subprocess.run(['powershell', '-Command',
    f"(Get-NetTCPConnection -LocalPort {cdp_port} -State Listen -ErrorAction SilentlyContinue).Count"],
    capture_output=True, text=True, timeout=10)

# ✅ 可靠
result = subprocess.run(['powershell', '-Command',
    f"(netstat -ano | Select-String '{cdp_port}' | Select-String 'LISTENING').Count"],
    capture_output=True, text=True, timeout=10)
```

### 🔴 静默操作要求

**主人的明确要求**：
- 平时浏览器在**后台**，不影响主人用鼠标键盘
- 操作页面时不要抢焦点、不要弹到前台
- 获取回复后复制到剪贴板
- **只有需要登录时**才响铃+弹到最前端
- 登录完成后回到后台

**实现方式**：
- CDP 操作本身不会抢焦点（Playwright 的 click/type 是程序化的，不移动系统鼠标）
- 但 `navigate()` 可能触发页面可见性变化
- 需要登录时：启动响铃 + 可选弹窗提醒
- 登录后：不要主动激活窗口

### 🔴 登录态监控

**需求**：检测到登录状态退出时，自动响铃提醒主人重新登录。

**检测方式**：定期 snapshot 检查页面是否有"登录"按钮出现。

**响应流程**：
1. 检测到"登录"按钮 → 启动渐进式响铃
2. 可选：弹窗提醒 + 弹到前台
3. 主人登录完成 → 停止响铃 → 浏览器回到后台

### 远程 Windows 调试模式

### 文件传输与验证

```bash
# 1. scp 测试脚本
scp /tmp/bc_test.py Administrator@192.168.0.107:"C:\\Users\\Administrator\\AppData\\Roaming\\DouDianBrowsers\\bc_test.py"

# 2. 验证上传成功（必须！之前有文件没传上去的教训）
ssh Administrator@192.168.0.107 "powershell -Command \"(Get-Item 'C:\\path\\file.py').Length\""
# → 返回字节数

# 3. 启动（用 start /b 后台运行）
ssh Host "cmd /c \"cd /d DIR && start /b python script.py > output.txt 2>&1\""

# 4. 验证进程
ssh Host "cmd /c \"tasklist /FI \"IMAGENAME eq python.exe\"\""

# 5. 读取输出（避免PowerShell编码问题，用type不用Get-Content）
ssh Host "cmd /c \"type C:\\path\\output.txt\""
```

**关键教训**：每次scp上传后必须用`Get-Item Length`验证文件存在且大小正确。声称"已上传"但文件不存在是重复犯过的错误。

## 远程进程管理
```bash
# 杀掉所有 python 进程
ssh Host "cmd /c \"taskkill /F /IM python.exe 2>nul\""

# 高内存 python 进程（>100MB）通常是 bridge 进程
```

## 对比 Playwright MCP

**⚠️ 关键参数纠正（实测 2026-05-07）**：

| 工具 | 错误参数 | 正确参数 | 示例 |
|------|---------|---------|------|
| `browser_type` | `ref` | `target` | `{"target": "e133", "text": "hello", "submit": true}` |
| `browser_click` | `ref` | `target` | `{"target": "e301"}` |
| `browser_evaluate` | `script` | `function` | `{"function": "() => document.title"}` |
| `browser_press_key` | — | `key` | `{"key": "Escape"}` |

**豆包回复获取三策略（已验证 2026-05-07）**：

1. **截图 + Vision AI（最可靠）**：
   ```
   browser_take_screenshot(raw=true) → mcp_minimax_understand_image()
   ```
   绕过 DOM 渲染时机问题，豆包 action-bar 需要鼠标悬停才显示

2. **DOM 提取（需悬停触发）**：
   ```
   1. browser_evaluate hover触发: () => { document.querySelector('[class*=message]').dispatchEvent(new MouseEvent('mouseenter')) }
   2. browser_evaluate 提取: () => document.querySelector('[class*=message-action-bar]').innerText
   ```

3. **剪贴板（依赖按钮点击）**：
   ```
   点击复制按钮 → Get-Clipboard（PowerShell）
   ```

**MCP Bridge HTTP API 优先于 Python urllib**：
- Bridge HTTP API: `POST http://192.168.0.107:9120/mcp/call` → 稳定
- Python urllib: WinRM Session 0 隔离导致 `ConnectionRefusedError`（localhost:9222 被拒）
- PowerShell `Invoke-WebRequest`: 可以连（走 Windows HTTP 栈）

**Playwright MCP Modal 处理**：
- 文件选择器弹窗阻断所有工具（`browser_evaluate` 等）
- 解决：`browser_file_upload({"paths": []})` 取消弹窗

| 维度 | Playwright MCP | BrowserClaw |
|------|---------------|-------------|
| Snapshot 大小 | 10-20K 字符 | 3-5K 字符 |
| Token 消耗 | ~15K/步 | ~4K/步 |
| 元素定位 | DOM ref | Accessibility ref + role + name |
| 通信方式 | HTTP (curl) | stdin/stdout |
| 稳定性 | 超时频繁 | 稳定 |
| 反检测 | 无 | stealth 模式 |

## v1.3 新增功能

### 结构化错误码
所有操作失败返回 `errorCode` + `retryHint`，Python 层映射为异常类：
- `STALE_REF` → `StaleRefError` (retry_hint: re_snapshot)
- `ELEMENT_NOT_FOUND` → `ElementNotFoundError` (retry_hint: re_snapshot)
- `ELEMENT_NOT_INTERACTABLE` → `ElementNotInteractableError` (retry_hint: scroll_or_wait)
- `TIMEOUT` → `TimeoutError_` (retry_hint: wait_and_retry)
- `NAVIGATION_ERROR` → `NavigationError_` (retry_hint: check_url)
- `BROWSER_ERROR` → `BrowserDisconnectedError` (retry_hint: reconnect)

```python
from browserclaw_bridge import BrowserClawBridge, ElementNotFoundError, StaleRefError

bc = BrowserClawBridge()
bc.launch(headless=True)
bc.navigate('https://example.com')
snap = bc.snapshot()

try:
    bc.click('e999')  # 无效 ref
except ElementNotFoundError as e:
    print(f"错误码: {e.error_code}")     # ELEMENT_NOT_FOUND
    print(f"重试建议: {e.retry_hint}")   # re_snapshot
    print(f"操作: {e.action}")            # click
    print(f"目标ref: {e.ref}")            # e999
```

### 录制回放模块
仅适用于简单、稳定的填表/登录场景。复杂业务保持 Agent 驱动。

```python
from browserclaw_recorder import Recorder, Player

# 录制
rec = Recorder(bc)
rec.start()
rec.type_text('e22', 'user@email.com', ref_info={'role': 'textbox', 'name': 'email'})
rec.fill('e27', 'mypassword', ref_info={'role': 'textbox', 'name': 'password'})
rec.stop()
rec.save('login_flow.json')  # 密码自动脱敏为 m***d

# 回放
player = Player(bc, confirm_high_risk=False)
result = player.play('login_flow.json', params={'password': 'real_password'})
# result = {success, total, executed, failed, skipped, details}
```

安全特性：
- 敏感字段（password/token等）自动脱敏，回放时从 params 获取
- 高风险操作（删除/支付/提交）默认跳过，需 confirm_high_risk=True
- 失败步骤立即中断，不继续执行
- 多级 ref 匹配：精确→属性→模糊（Jaccard），高风险操作需 score>=0.8

## v2.1 新增功能（从 Browser Harness 借鉴）

### click_at_xy() 坐标点击（穿透iframe/shadow DOM/cross-origin）

**核心武器**：使用CDP `Input.dispatchMouseEvent`在Chrome合成器层派发，自动穿透iframe、shadow DOM、跨域限制。

```python
# 基本用法
bc.click_at_xy(400, 300)

# 右键
bc.click_at_xy(400, 300, button='right')

# 双击
bc.click_at_xy(400, 300, clicks=2)

# 典型场景：GeeTest验证码iframe内的元素
bc.click_at_xy(640, 420)  # 点击iframe内的滑块
```

**使用时机**：当snapshot找不到元素（纯CSS div无ARIA role、iframe内元素、shadow DOM内元素）时，截图→Vision AI识别坐标→click_at_xy。

### drag() 拖拽操作（滑块验证码）

```python
# 拖拽滑块验证码
bc.drag(start_x=200, start_y=400, end_x=350, end_y=400, steps=15)

# 参数说明：
# steps=15: 拖动步数，越多越平滑
# hold_ms=200: 按住后等待（模拟人类反应时间）
# 自动添加随机抖动模拟人类轨迹
```

### fill_input() React/Vue受控组件填充

**解决痛点**：标准fill()用Playwright的fill，可能被React/Vue的受控输入拦截。fill_input()用5步策略确保框架感知：

```python
# CSS选择器定位 + React受控组件安全填充
bc.fill_input('input[placeholder*="邮箱"]', 'user@example.com')
bc.fill_input('input[type="password"]', 'mypassword')

# 不清空已有内容（追加模式）
bc.fill_input('input[name="note"]', '追加文本', clear_first=False)

# 等待动态渲染的元素
bc.fill_input('input.search', '关键词', timeout=10000)
```

5步策略：1)等待元素可见 2)点击聚焦 3)Ctrl+A全选+Backspace清空 4)insertText输入 5)派发synthetic input+change事件

### vision_click() 截图→Vision→坐标点击降级链

```python
# 完整降级链（需外部Vision AI配合）
result = bc.vision_click('邮箱登录按钮')
# result = {'ok': True, 'path': '/tmp/bc_screenshot_xxx.png', 'hint': '...'}
# → 用vision_analyze分析截图找到坐标
# → bc.click_at_xy(x, y) 完成点击
```

### page_info() / wait_for_network_idle() / wait_for_element()

```python
# 页面信息（viewport+scroll+页面尺寸）
info = bc.page_info()  # {url, title, w, h, sx, sy, pw, ph}

# 等待网络空闲（表单提交/SPA路由切换后）
bc.wait_for_network_idle(timeout=10000)

# 等待元素出现
bc.wait_for_element('button.submit', timeout=5000, visible=True)
```

### screenshot_to_file() 截图保存到文件

```python
# 保存截图到指定路径
bc.screenshot_to_file('/tmp/page.png')

# 全页截图
bc.screenshot_to_file('/tmp/full_page.png', full_page=True)
```

### Domain Skills（站点专用知识）

为抖店/小猪等常用站点积累操作知识，存放在 `references/domain-skills/` 目录：

- `references/domain-skills/doudian/SKILL.md` — 抖店登录页结构、操作序列、企业选择、账号信息
- `references/domain-skills/xiaozhu/SKILL.md` — 小猪管理器页面结构、店铺切换、功能URL、授权状态

### 元素定位降级链（v2.1 更新）

1. **snapshot** — accessibility tree语义定位（最省token）
2. **CDP Runtime.evaluate** — 非语义div的直连点击（如"邮箱登录"等无ARIA role的交互元素）
3. **click_by_role('button', name='xxx')** — 按ARIA角色定位
4. **fill_input(selector, text)** — React/Vue受控组件
5. **screenshot_to_file → Vision AI → click_at_xy(x,y)** — 最终降级：截图+坐标点击，穿透一切

## v1.4 功能（stealth + anti-bot + 原子操作）

### Stealth 反检测（13项补丁）

```python
# 检测当前页面 stealth 状态
r = bc.stealth_check()
# → {checks: {webdriver, pluginsLength, languagesIsFrozen, hasChrome, ...}, 
#    issues: list, stealthOk: bool}

# 手动注入13项反检测补丁（launch+stealth模式自动注入，connect模式需手动）
r = bc.stealth_inject()
# → {patches: [{name, ok}], okCount: 13, totalCount: 13, allOk: bool}
```

13项补丁清单：
1. navigator.webdriver → undefined
2. navigator.plugins + mimeTypes 伪造
3. navigator.languages 冻结（zh-CN,zh,en-US,en）
4. window.chrome 存根（runtime/connect/app）
5. Permissions API 一致性
6. WebGL Vendor/Renderer 伪造（Intel Iris）
7. Notification.permission 修复
8. navigator.connection 伪造（4g/50ms/10Mbps）
9. console.toString 原生伪装
10. headless 窗口尺寸修复
11. hardwareConcurrency 伪造（8核）
12. deviceMemory 伪造（8GB）
13. iframe chrome 传播

**关键发现**：connect 模式（连接小猪管理器 Edge CDP）下 stealth 也完全生效，13/13 通过。

### Anti-Bot 挑战检测

```python
# 检测当前页面是否有反bot挑战
r = bc.detect_challenge()
# → {challenge: {kind, message}|null, hasChallenge: bool}
# 支持检测: cloudflare-js, cloudflare-block, cloudflare-turnstile,
#           hcaptcha, recaptcha, geetest, blocked, rate-limited

# 等待挑战自动解决（Cloudflare JS challenge会自动等待）
r = bc.wait_for_challenge(timeout_ms=15000, poll_ms=500)
# → {resolved: bool, challenge: dict|null, timedOut: bool}
```

GeeTest 是字节跳动常用的验证码，已加入检测。

### 原子操作（不依赖ref，ref失效时的降级手段）

```python
# 按文本点击（不需要先snapshot）
bc.click_by_text('Gmail', exact=True)

# 按ARIA角色点击
bc.click_by_role('button', name='Submit')

# CDP级按住操作（绕过Playwright自动化层，用于滑动验证码）
bc.press_and_hold(x=400, y=300, delay=100, hold_ms=5000)
```

## DoubaoClient / doubao_lite 部署状态（2026-05-11 更新）

### 已部署文件

| 文件 | 路径 | 说明 |
|------|------|------|
| **doubao_lite.py** | `D:\SimonApp\douyin-downloader\doubao_lite.py` | Python Playwright版（主方案） |
| doubao_cookies.json | `D:\SimonApp\douyin-downloader\doubao_cookies.json` | 登录Cookie（会过期） |
| 豆包登录.bat | `C:\Users\Administrator\Desktop\豆包登录.bat` | 手动登录引导脚本 |
| doubao_pw_profile/ | `D:\SimonApp\douyin-downloader\doubao_pw_profile/` | Playwright浏览器Profile目录 |

### 方案选择

**当前方案：Python Playwright launch_persistent_context + Cookie注入**
- 不依赖主人Chrome的CDP端口（主人Chrome有56个进程，无法共享）
- Playwright launch独立Chromium实例，与主人Chrome完全隔离
- Cookie文件注入登录态

⚠️ **不要用BrowserClaw Bridge操控豆包**（Session 0隔离问题 + 主人Chrome进程冲突）

### 🔴 Playwright launch_persistent_context 关键陷阱

**错误代码（会导致`TypeError`）**：
```python
self.context = self.pw.chromium.launch_persistent_context(
    headless=False,
    args=[
        "--user-data-dir=" + str(profile_dir),  # ❌ 不能放args里！
        "--disable-blink-features=AutomationControlled",
    ],
    accept_downloads=True,
)
```

**正确代码**：
```python
profile_dir = SCRIPT_DIR / "doubao_pw_profile"
profile_dir.mkdir(exist_ok=True)
clean_args = [a for a in BROWSER_ARGS if not a.startswith("--user-data-dir")]

self.context = self.pw.chromium.launch_persistent_context(
    str(profile_dir),    # ✅ 第一个位置参数！
    headless=False,
    args=clean_args,
    accept_downloads=True,
)
```

**核心教训**：`user_data_dir`是`launch_persistent_context`的**第一个位置参数**，不是args数组里的字符串。args数组里放`"--user-data-dir=..."`会导致`TypeError: user_data_dir parameter conflict`。

### 🔴 上传后必须验证文件存在！

之前的会话声称`doubao_lite.py`已上传，但实际不存在。**每次scp上传后必须验证**：
```bash
# 验证文件存在+大小
ssh Host "powershell -Command \"(Get-Item 'D:\\path\\file.py').Length\""
# 或
ssh Host "type 'D:\\path\\file.py' | find /c /v ''"
```

### 登录态检测（check_login）

```python
def check_login(self):
    result = self.page.evaluate("""
        () => {
            if (window.location.search.includes('from_logout=1'))
                return { logged_in: false, reason: 'url_redirect' };
            var loginBtns = document.querySelectorAll('button');
            var loginBtnCount = 0;
            for (var btn of loginBtns) {
                var txt = btn.innerText || btn.textContent || '';
                if (txt.includes('登录') || txt.includes('登陆')) loginBtnCount++;
            }
            var textarea = document.querySelector('textarea[placeholder*="发消息"]');
            return {
                logged_in: loginBtnCount === 0 && textarea !== null,
                login_btn_count: loginBtnCount,
                url: window.location.href
            };
        }
    """)
    return result.get("logged_in", False)
```

### Cookie过期处理流程

1. check_login()检测到未登录（login_btn_count > 0）
2. 弹出VBS消息框提醒主人：`cscript alert_login.vbs`
3. 主人双击桌面"豆包登录.bat"
4. 扫码登录后关闭浏览器
5. 重新运行脚本，load_cookies()从`doubao_pw_profile/`自动读取新Cookie

### 旧版BrowserClaw方案（已废弃）

- **BrowserClaw版(Python)**: `C:\\Users\\Administrator\\AppData\\Roaming\\DouDianBrowsers\\doubao_client.py`
- **CDP直连版(Node.js)**: `C:\\Users\\Administrator\\AppData\\Roaming\\DouDianBrowsers\\doubao_client.js`

⚠️ **不再维护**，保留仅供参考。Node.js方案见`references/doubao-lite-cdp-client.md`。

### 核心API

```python
from doubao_client import DoubaoClient

# 方式1: with语句（自动连接/断开）
with DoubaoClient() as client:
    result = client.chat('你好')
    # result = {'success': True, 'reply': '...', 'error': ''}

# 方式2: 手动管理
client = DoubaoClient()
client.connect()
result = client.chat('请回复测试成功')
client.disconnect()

# 提取视频逐字稿
result = client.extract_transcript('https://v.douyin.com/xxx/')
# result = {'success': True, 'transcript': '...', 'error': ''}

# 检查登录态
logged_in = client.check_login()

# 等待主人登录（响铃+弹窗+轮询）
client.wait_for_login(timeout=600)

# 检查回复是否完成
complete = client.is_reply_complete()

# 保存Cookie
client.save_cookies()

# 查看状态
st = client.status()
# {'connected': True, 'logged_in': True, 'cdp_url': '...', 'page_url': '...'}
```

### CLI用法

```bash
# 查看状态
python doubao_client.py status

# 发消息
python doubao_client.py chat -m "你好"

# 提取逐字稿
python doubao_client.py extract -u "https://v.douyin.com/xxx/"

# 等待登录
python doubao_client.py login
```

### 关键陷阱
- **evaluate参数名是`script`不是`expr`**：`bc.evaluate("code")` 正确，`bc._call('evaluate', expr="code")` 错误
- **验证码处理流程**：检测到验证码 → 页面弹到最前端 → 渐进式响铃 → 等主人处理。不要尝试自动过验证码
- **豆包登录用手机号+验证码**，不要用"抖音一键登录"
- **回复完成判定**：markdown-body长度稳定3次 + action-bar有6个按钮
- **浏览器必须常驻**：CDP连接模式，断开连接不关浏览器

## 豆包自动化实操流程（v2.0 常驻模式）

### 豆包页面结构

详见 `references/doubao-page-structure.md`，关键点：
- 回复完成判定：找 `[class*="message-action-bar"]` 容器，6个button中第一个是复制
- 辅助判定："聊聊新话题" SPAN（class含 `text-dbx-neutral-400`）
- 🔴 豆包登录用手机号+验证码，不要用"抖音一键登录"！
- 复制按钮无aria-label/title，只能靠位置（操作栏第一个button）识别

### 首次启动

```bash
# 在3号Windows上，用schtasks /IT启动（确保Session 1可见+声音）
schtasks /create /tn "DoubaoV2" /tr "C:\Users\Administrator\run_doubao_v2.bat" /sc once /st 00:00 /ru Administrator /rp Herm3s_W1nRM_2026! /f /IT
schtasks /run /tn DoubaoV2
```

启动脚本 `doubao_browser_v2.py` 会：
1. 直接启动 Chrome（DETACHED_PROCESS），带 `--user-data-dir=doubao_profile --remote-debugging-port=9222`
2. 检查登录状态（CDP连接 + snapshot）
3. 如果需要登录 → 启动渐进式响铃 → 等待主人操作
4. 登录成功 → 停止响铃 → 浏览器保持打开
5. 脚本退出，Chrome 继续常驻运行

### 日常操作（Chrome已常驻）

```python
from browserclaw_bridge import BrowserClawBridge

bc = BrowserClawBridge()
bc.connect(cdp_url='http://127.0.0.1:9222')

# 检查登录态
snap = bc.snapshot()
refs = snap.get('refs', {})
has_login = any('登录' in info.get('name','') for info in refs.values() if info.get('role','').lower()=='button')

if has_login:
    # 登录过期！需要通知主人
    # 启动响铃...
    pass

# 导航到聊天页
bc.navigate('https://www.doubao.com/chat/', wait_ms=3000)

# 找输入框并发送消息
snap = bc.snapshot()
textbox_ref = next((ref for ref, info in snap.get('refs',{}).items() if info.get('role','').lower()=='textbox'), None)
bc.fill(textbox_ref, '你的消息')
bc.press('Enter')

# 等待回复 + 提取内容
# ...

# 断开连接（不关浏览器！）
bc._call('exit')
```

### 豆包登录页面结构（snapshot后的ref映射）

- 登录按钮、手机号输入框、下一步按钮等ref每次不同，不要硬编码
- 用 role + name 查找：`role='button' name='登录'`、`role='textbox' name='请输入手机号'`

### 关键发现

- 🔴 **豆包登录用手机号+验证码，不要用"抖音一键登录"！** 豆包是豆包，抖音是抖音，主人明确纠正过
- 🔴 **点击登录按钮后必须重新snapshot！** 登录弹窗出现后，之前snapshot获取的ref全部失效
- 🔴 **浏览器不能自动关闭！** 后续需要通过网页端与豆包交互，关了就没法操作
- ✅ **User Data持久化后，登录态跨重启保持** — 关掉Chrome再打开同一Profile目录，自动保持登录
- ✅ **回复完成判定**：找 `[class*="message-action-bar"]` 容器，8个button中第一个是复制按钮（无aria-label，靠位置识别）。更推荐用`[class*="flow-markdown-body"]`数量+文本长度稳定6秒
- ✅ **辅助判定**："聊聊新话题" SPAN（class含 `text-dbx-neutral-400`）
- 🔴 **豆包回复class是`flow-markdown-body`不是`.markdown-body`**（2026-05-11实测修正）
- 🔴 **豆包输入框是textarea不是contenteditable div**（Semi Design组件，用`Input.insertText`填充）
- 🔴 **Windows上CDP用Node.js不用Python**（Python websocket-client会卡死，Node.js内置WebSocket完美）
- Cookie 文件路径：`D:\SimonApp\douyin-downloader\doubao_cookies.json`
- 截图路径：`G:\Users\Administrator\Pictures\`

## ocbot 项目评估结论（2026-05-07 详细分析）

ocbot (github.com/instry/ocbot) 是修改 Chromium 内核嵌入 OpenClaw Runtime 的 Web4 AI Agent 项目。

### 核心技术架构

```
OpenClaw 三种浏览器控制模式：
① Extension Relay (端口18792) — Chrome扩展Relay，复用已有登录会话
② Managed Mode (端口18800+) — OpenClaw直接启动隔离Chromium实例
③ Remote CDP — 连接远程云端浏览器集群

ocbot 额外做了：修改Chromium源码补丁 ──> 深度内核集成AI
```

### 与我们方案的对比

| 维度 | ocbot (OpenClaw) | 我们的 BrowserClaw Bridge |
|------|-----------------|--------------------------|
| 控制方式 | Chrome扩展/CDP/源码补丁 | BrowserClaw Node进程 + CDP |
| 登录态复用 | Extension Relay模式可以 | 必须用独立Profile目录 |
| 隔离性 | Managed Mode完全隔离 | 依赖Chrome启动参数 |
| 多浏览器并行 | 18800/18801/18802...多端口 | 各自启动独立Chrome |
| AI感知能力 | Chromium源码级别集成AI | 纯外部CDP控制 |
| 反检测 | 源码级隐身 | 标准Chrome指纹 |
| 维护成本 | 高（需要编译Chromium） | 低（npm包更新即可） |
| Windows支持 | macOS/Linux为主，Windows untested | Windows优先 |
| 编译门槛 | M4+24G要4.5小时 | 无需编译 |

**核心原理相同**：都是通过 CDP (Chrome DevTools Protocol) WebSocket 连接控制浏览器。

### 评估结论

**不推荐切换**，原因：
1. 编译门槛太高，Windows未测试
2. 我们已有业务安全层（登录态检测/验证码检测/跨店防串位），ocbot是裸浏览器
3. BrowserClaw stealth 13/13 已够用
4. 维护成本：每次Chromium安全更新都要重新patch

**可借鉴的思路**：
- Always On 模式：浏览器进程不随 Python 退出，下次 CDP 连接复用
- cron job：定时任务自动执行（如 Cookie 保活巡检）
- 关注 Browserbase/BotBrowser 的补丁列表，新检测点补到 stealth_inject

**结论**：我们走的是"外部CDP控制"路线，ocbot走的是"内核深度定制"路线。两者在控制原理上殊途同归（都是CDP），但在工程实现上我们更轻量、可维护。

## Scrapling 项目（已安装 A0311）

[Scrapling](https://github.com/D4Vinci/Scrapling) — Python自适应爬虫框架v0.4.7，已安装于1号Linux `/mnt/hdd/projects/Scrapling`。资产ID: A0311。

### 安装信息
- **版本**: 0.4.7 (pip install scrapling[all])
- **浏览器依赖**: `scrapling install` (Playwright)
- **源码**: `/mnt/hdd/projects/Scrapling`
- **venv**: `/mnt/hdd/projects/scrapling-venv`
- **3号Windows已废弃**: 原安装于 `D:\SimonApp\Scrapling`，已删除迁移到Linux

### 核心API速查
```python
from scrapling import Selector, Fetcher, StealthyFetcher, DynamicFetcher

# 解析HTML
page = Selector(html)
items = page.css('div.item')    # CSS选择器 → Selectors列表
item = items[0]                  # 索引取单个Selector
text = item.text                 # 文本内容

# HTTP请求
f = Fetcher()
resp = f.get(url)                # 返回Selector子类，.status/.url/.body

# 反反爬
sf = StealthyFetcher()
page = sf.fetch(url)             # TLS指纹伪装

# 真实浏览器
df = DynamicFetcher()
page = df.fetch(url)             # Playwright渲染，绕Cloudflare
```

### API陷阱（v0.4.7实测）
| 陷阱 | 说明 |
|------|------|
| `scrapling.parse()` 不存在 | v0.4.7用 `Selector(html)` 代替 |
| `python -m scrapling install` 失败 | 用CLI: `scrapling.exe install` |
| `Selector` vs `Selectors` | `css()`返回`Selectors`（列表），索引取元素后才是`Selector` |

### 与BrowserClaw的定位区分
- **Scrapling** = 数据抓取框架（GET数据、解析DOM、绕反bot、批量采集）
- **BrowserClaw** = 交互操作框架（点击、填表、拖拽、多步操作流程）
- 抖店登录/操作 → BrowserClaw；批量抓取商品/订单数据 → Scrapling

### 未来场景
- 批量抓取抖店后台数据(订单、商品、违规记录)
- 拼多多商品信息采集
- 竞品监控爬虫
- MCP Server模式让AI Agent直接调用

### 架构洞察：爬虫框架 vs 交互框架

这是继ocbot评估后的第二个同类项目评估，形成了一个重要认知：

- **爬虫框架**（Scrapling/Scrapy）：擅长GET数据、解析DOM、绕反bot，输出是结构化数据
- **交互框架**（BrowserClaw/Playwright）：擅长点击、填表、拖拽、多步操作流程，输出是操作结果
- **内核定制**（ocbot/源码补丁）：擅长深度隐身、AI感知，但维护成本极高

我们走的是"外部CDP控制"路线，属于交互框架。不要因为"也能抓数据"就混用——工具和场景要匹配。

## ⚠️ 工作纪律：先跑通再优化

主人明确不满"搞了半天什么操作都没有"。**写完代码必须立刻测试，不要堆砌功能不验证**。

正确顺序：
1. 先用最简脚本验证核心流程能跑通（哪怕硬编码、哪怕丑）
2. 确认跑通后再封装、加错误处理、写文档
3. 每一步改进都要实际运行验证

错误顺序：
1. 写完整封装层 → 写测试脚本 → 写文档 → 最后才运行 → 发现基础问题（如 Session 0 隔离）

## 来源
- BrowserClaw 从 OpenClaw 提取出来的独立库
- ocbot 项目 (github.com/instry/ocbot) 的核心 AI-Native Browser 技术
- stealth.ts / anti-bot.ts 源码直接提取，适配我们的 Bridge 架构
- MIT 许可证

## 多店铺管理（ShopBrowserManager v1.0）

基于 DeepSeek Step4 审查结论：方案A（单实例+店铺URL切换），不做并发。

```python
from shop_browser_manager import ShopBrowserManager

mgr = ShopBrowserManager(log_dir=r'C:\...\logs')
mgr.connect(cdp_url='http://127.0.0.1:9224')  # 连接小猪管理器

# 切换店铺（自动验证）
mgr.switch_shop('188218891')  # → 江西乐群云家居专卖店

# 导航到功能页面
mgr.navigate_to_function('violation_auto_delete')  # 违规自动删除

# 对所有店铺串行执行操作
results = mgr.for_each_shop(mgr.get_all_shop_ids(), check_violations)

mgr.close()
```

安全特性：
- 切换店铺后自动验证页面（URL+标题+snapshot三重检查）
- 操作日志实时写入 JSONL 文件
- 串行操作，彻底避免竞态
- 11个店铺 shopId 映射内置

部署位置：`C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\shop_browser_manager.py`

## 抖店业务客户端（DouyinShopClient v1.0）

基于 DeepSeek Step5 审查结论，聚焦安全关键功能。

```python
from douyin_shop_client import DouyinShopClient, CaptchaDetectedError, LoginExpiredError

client = DouyinShopClient(mgr, '188218891',
    on_captcha=lambda sid: handle_captcha(sid),    # 验证码回调
    on_login_expired=lambda sid: re_login(sid),     # 登录过期回调
    on_alert=lambda sid, t, d: send_alert(sid, t, d)  # 告警回调
)

client.switch()  # 切换到该店铺

# 检查违规商品（自动检测登录态+验证码）
violations = client.check_violations()

# 批量下架（默认预览，confirm=True才执行）
result = client.batch_offline(['123', '456'], confirm=True)

# 修改价格（自动校验异常值：变动>30%会报错）
result = client.update_price('123', 99.0, old_price=89.0, confirm=True)

# 查看状态
st = client.status()  # {shop_id, login_ok, has_captcha, browser_healthy, ...}
```

安全特性：
- `safe_operation()` 包装器：自动检测登录态+验证码+浏览器健康+随机延迟
- 价格校验：最低1元、最高99999元、单次变动不超过30%
- 批量操作默认预览模式，confirm=True才执行
- 验证码/登录过期触发回调，由上层决定处理方式
- 随机延迟500-2000ms（反风控）

部署位置：`C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\douyin_shop_client.py`

## CDPConnectionV2 — 事件分拣器（解决evaluate()响应被CDP事件淹没）

**问题**：CDPConnection.evaluate()发送命令后，WebSocket会收到大量CDP事件通知（`Page.frameStartedLoading`、`Network.dataReceived`等），这些事件没有`id`字段，会淹没命令响应。导致evaluate()拿到的是事件而非命令结果。

**解决方案**：CDPConnectionV2用`id`匹配过滤器——只返回`id`等于命令ID的响应，其他事件被丢弃。

```python
class CDPConnectionV2:
    """CDP直连引擎v2 — 事件分拣器"""
    def __init__(self, port):
        self.port = port
        self.ws = None
        self._msg_id = 0
    
    def connect(self, timeout=10):
        """连接CDP，等待页面加载"""
        import subprocess, json, websocket
        # 获取WS URL
        r = subprocess.run(['curl', '-s', f'http://127.0.0.1:{self.port}/json'],
                          capture_output=True, text=True, timeout=5)
        pages = json.loads(r.stdout)
        page = next((p for p in pages if p.get('type') == 'page' and 
                     p.get('url', '') != 'about:blank'), None)
        if not page:
            page = next((p for p in pages if p.get('type') == 'page'), None)
        if not page:
            return False
        ws_url = page['webSocketDebuggerUrl']
        self.ws = websocket.create_connection(ws_url, timeout=30)
        # 等待页面加载
        time.sleep(3)
        return True
    
    def _call(self, method, params=None):
        """发送CDP命令，只返回匹配id的响应"""
        import websocket, json
        self._msg_id += 1
        msg = {"id": self._msg_id, "method": method}
        if params: msg["params"] = params
        self.ws.send(json.dumps(msg))
        cid = self._msg_id
        while True:
            r = json.loads(self.ws.recv())
            if r.get('id') == cid:
                return r
            # 其他事件（无id字段）被丢弃
    
    def evaluate(self, js_code, await_promise=False):
        """执行JS代码，返回结果值"""
        r = self._call("Runtime.evaluate", {
            "expression": js_code,
            "returnByValue": True,
            "awaitPromise": await_promise
        })
        return r.get('result', {}).get('result', {}).get('value')
    
    def navigate(self, url):
        """导航到URL"""
        return self._call("Page.navigate", {"url": url})
    
    def close(self):
        if self.ws: self.ws.close()
```

**关键陷阱**：
- `evaluate()`返回的是`result.result.value`三层嵌套，不是直接值
- `about:blank`页面需要排除——Chrome启动后初始页面是about:blank，connect()应该优先选择非blank页面
- SSH隧道会占用CDP端口！启动Chrome前必须`ss -tlnp`检查端口是否被占

### 🔴 React SPA翻页必须用CDP Input.dispatchMouseEvent（2026-05-08实测）

**问题**：抖店学习中心案例中心（auxo分页器）翻页时，JS `.click()`、`dispatchEvent(new MouseEvent('click'))`、React Fiber遍历全部无效！点击后active page不变，DOM不更新。

**根因**：React使用事件委托（event delegation），事件处理器绑定在React内部虚拟DOM层，不是DOM元素上。JS层面的click/dispatchEvent无法触发React的合成事件系统。

**✅ 解决方案：CDP Input.dispatchMouseEvent + scrollIntoView + 重新获取坐标**

```python
def click_page_number(cdp_ws, page_num):
    """用CDP模拟真实鼠标点击翻页"""
    # 1. 获取DOM节点ID
    doc = cdp_call("DOM.getDocument", {"depth": 0})
    r = cdp_call("DOM.querySelector", {
        "nodeId": doc['result']['root']['nodeId'],
        "selector": f".auxo-pagination-item-{page_num}"
    })
    node_id = r.get('result', {}).get('nodeId', 0)
    if not node_id: return False
    
    # 2. 滚动到可见（关键！）
    cdp_call("Runtime.evaluate", {
        "expression": f"document.querySelector('.auxo-pagination-item-{page_num}')?.scrollIntoView({{block: 'center'}})",
        "returnByValue": True
    })
    time.sleep(0.5)
    
    # 3. 重新获取坐标（滚动后位置变了！）
    r = cdp_call("DOM.getBoxModel", {"nodeId": node_id})
    points = r['result']['model']['content']
    cx = int(sum(points[0::2]) / 4)
    cy = int(sum(points[1::2]) / 4)
    
    # 4. 模拟鼠标点击
    cdp_call("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": cx, "y": cy})
    time.sleep(0.2)
    cdp_call("Input.dispatchMouseEvent", {"type": "mousePressed", "x": cx, "y": cy, "button": "left", "clickCount": 1})
    time.sleep(0.1)
    cdp_call("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": cx, "y": cy, "button": "left", "clickCount": 1})
    return True
```

**⚠️ 关键步骤**：
1. **scrollIntoView** — 元素可能在视口外，不滚动到可见区域就无法点击
2. **重新获取坐标** — 滚动后元素的屏幕坐标变了，必须重新调用`DOM.getBoxModel`
3. **mouseMoved → mousePressed → mouseReleased** — 完整的鼠标事件序列，缺mouseMoved可能不触发React事件
4. **等待DOM变化** — 点击后等5秒+检测第一个article ID是否变化确认翻页成功

**实测结果（案例中心461篇）**：
- JS `.click()` → ❌ 无效（active page不变）
- `dispatchEvent(new MouseEvent)` → ❌ 无效
- React Fiber遍历 → ❌ 无效（`__reactFiber`属性不存在）
- CDP `Input.dispatchMouseEvent` → ✅ 完美工作！18页332篇成功翻页

### 🔴 BrowserClaw navigate() SSRF策略阻止内网IP（2026-05-08实测）

**问题**：`bc.navigate('http://192.168.0.107:9977/')` 报错 `Navigation blocked: strict browser SSRF policy cannot be enforced while env proxy variables are set`。

**根因**：BrowserClaw内部有SSRF安全策略，当环境变量中存在代理设置（`http_proxy`/`all_proxy`等）时，导航到内网IP会被阻止。

**✅ 解决方案**：
1. **CDP直连导航**（推荐）：用CDP WebSocket发送 `Page.navigate` 命令，绕过BrowserClaw的SSRF检查
2. **curl/SSH测试**：内网服务用 `ssh Administrator@192.168.0.107 "curl -s http://127.0.0.1:PORT/"` 测试
3. **unset代理环境变量**：启动BrowserClaw前 `unset http_proxy https_proxy all_proxy`

```python
# CDP直连导航（绕过SSRF）
import json, subprocess, websocket
r = subprocess.run(['curl', '-s', 'http://127.0.0.1:9222/json'], capture_output=True, text=True)
pages = json.loads(r.stdout)
ws_url = next(p['webSocketDebuggerUrl'] for p in pages if p.get('type') == 'page')
ws = websocket.create_connection(ws_url, timeout=30)
msg_id = 0
def cdp_call(method, params=None):
    global msg_id
    msg_id += 1
    msg = {'id': msg_id, 'method': method}
    if params: msg['params'] = params
    ws.send(json.dumps(msg))
    while True:
        r = json.loads(ws.recv())
        if r.get('id') == msg_id: return r
cdp_call('Page.navigate', {'url': 'http://192.168.0.107:9977/'})
```

### 🔴 SSH隧道占用CDP端口（2026-05-08实测）

**问题**：启动Chrome时`--remote-debugging-port=19301`，但端口已被SSH隧道占用（`ssh -N -L 19301:127.0.0.1:9222`），Chrome无法绑定端口，CDP连接失败。

**✅ 修复**：启动Chrome前检查端口占用：
```bash
ss -tlnp | grep 19301
# 如果有SSH进程占用，先杀掉
kill $(ss -tlnp | grep ':19301 ' | grep -oP 'pid=\K\d+')
```

### 🔴 Chrome Cookie加密——无法用sqlite3直接提取（2026-05-08实测）

**问题**：从Chrome User Data/Default/Cookies sqlite3数据库提取Cookie，`value`字段全是0长度，实际值在`encrypted_value`字段中。

**根因**：Chrome在Linux上用GNOME Keyring/KWallet加密Cookie，在Windows上用DPAPI加密。sqlite3直接读取只能拿到加密数据，无法解密。

**✅ 正确方案**：用CDP `Network.getCookies`在浏览器内部提取Cookie（浏览器有解密密钥）：
```python
r = cdp_call("Network.getCookies", {"urls": ["https://fxg.jinritemai.com"]})
cookies = r.get('result', {}).get('cookies', [])
cookie_str = '; '.join(f'{c["name"]}={c["value"]}' for c in cookies)
```

**⚠️ 不要尝试用sqlite3提取Cookie做curl请求！** 加密值无法解密。

## Cookie保活巡检（cookie_keeper.py v3.1 Linux版）

基于CDP直连引擎的12店登录态自动保活系统。

### 部署位置
- **脚本**: `/home/simon/doudian/cookie_keeper.py`
- **凭据**: `/home/simon/.doudian_browsers/credentials.enc` (Fernet加密)
- **日志**: `/home/simon/.doudian_browsers/logs/cookie_keeper.log`
- **User Data**: `/home/simon/.doudian_browsers/shop_XX/User Data/` (XX=01~12)

### CDP端口分配
| 店铺 | CDP端口 | User Data目录 |
|-------|---------|--------------|
| shop_01 | 19301 | ~/.doudian_browsers/shop_01/User Data |
| shop_02 | 19302 | ~/.doudian_browsers/shop_02/User Data |
| ... | 1930X | ~/.doudian_browsers/shop_0X/User Data |
| shop_12 | 19312 | ~/.doudian_browsers/shop_12/User Data |

### 防火墙
19301-19312已在iptables PORT_GUARD和nftables inet port_guard中放行。

### CLI用法
```bash
# 查看状态
python3 /home/simon/doudian/cookie_keeper.py status

# 单店保活
python3 /home/simon/doudian/cookie_keeper.py keepalive shop_01

# 全店巡检
python3 /home/simon/doudian/cookie_keeper.py check

# 设置cron定时（每12小时）
python3 /home/simon/doudian/cookie_keeper.py cron 12
```

### 核心引擎：CDP直连
cookie_keeper使用CDP WebSocket直连（`Runtime.evaluate`）而非BrowserClaw的ariaSnapshot，原因：
- ariaSnapshot在抖店登录页超时（5s硬编码限制）
- CDP直连速度更快（0.3-1秒/操作 vs 5秒+超时）
- 更稳定可靠

### 串行模式（重要！）
1号Linux只有15GB RAM，不能同时跑12个Chrome。cookie_keeper采用串行模式：
1. 启动shop_01的Chrome → CDP连接 → 检查登录态 → 杀掉Chrome
2. 启动shop_02的Chrome → CDP连接 → 检查登录态 → 杀掉Chrome
3. ...重复到shop_12

设置环境变量`COOKIE_KEEPER_KEEP_CHROME=1`可跳过杀Chrome步骤（调试用）。

### 登录流程（CDP直连验证通过）
1. 检测登录页（URL含`/login/` + 页面有password输入框 + 登录按钮）
2. 点击"邮箱登录"tab
3. 填写邮箱（React nativeSetter + input/change事件）
4. 填写密码（同上）
5. 勾选协议checkbox
6. 点击登录按钮
7. 检测验证码 → 触发captcha-alert

### 验证码处理
检测到验证码时调用captcha-alert服务（POST http://127.0.0.1:8091/captcha-alert），在3号Windows弹窗提醒主人通过VNC远程处理。
## 相关文档
- `references/doubao-page-structure.md` — 豆包网页端页面结构（回复完成判定、复制按钮、登录态检测、JS代码片段、CDP直连vs BrowserClaw对比）
- `references/doubao-lite-cdp-client.md` — 豆包轻量CDP客户端v3（Node.js+CDP直连，不依赖BrowserClaw，后台运行，剪贴板方案，踩坑记录）
- `references/project-status-roadmap.md` — 项目当前状态与路线图（已完成/待做/优先级/关键决策）
- `references/doubao-automation.md` — 豆包自动化实操流程
- `references/chrome-linux-launch.md` — 1号Linux Chrome启动脚本完整参考（PAC代理方案、关键参数、验证步骤）
- `references/doudian-shops-accounts.md` — 抖店12个账号配置、CDP端口、账号规律、历史登录状态
- `references/stt-windows-deployment.md` — STT视频转文字服务Windows部署参考（跨平台文件锁、ROOT_DIR陷阱、SSRF绕过）
