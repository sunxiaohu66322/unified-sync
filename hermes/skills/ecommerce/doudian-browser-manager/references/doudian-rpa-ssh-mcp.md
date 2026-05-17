# doudian-rpa MCP Server 架构 (2026-05-11)

## 背景

抖店12店自动化MCP Server，从BrowserClaw Bridge HTTP模式演进到SSH subprocess临时文件模式。

## 演进历程

### v1: BrowserClaw Bridge HTTP (已废弃)
- Bridge监听9120端口
- doudian-rpa通过curl调用Bridge
- 问题：Bridge是subprocess模式，不是HTTP服务，9120永远不会有服务响应

### v2: CDP direct (已废弃)
- 直接连接Chrome CDP端口9222
- 问题：User Data被占用时无法连接，且Session 0问题

### v3: SSH subprocess MCP Server (当前)
- MCP Server通过SSH subprocess执行Windows Python脚本
- stdin被MCP JSON-RPC占用，不能通过stdin传数据
- 解决：临时文件方式

## SSH临时文件执行方式

```python
# 1. 将Python代码写入临时文件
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

# 2. SSH执行：通过PowerShell WriteAllBytes写文件，再执行
subprocess.run([
    "ssh", "Administrator@192.168.0.107",
    f"powershell -Command \"[System.IO.File]::WriteAllBytes('C:\\Users\\Administrator\\AppData\\Roaming\\DouDianBrowsers\\tmp_snapshot.py', [System.Convert]::FromBase64String('{ENCODED}')); python C:\\Users\\Administrator\\AppData\\Roaming\\DouDianBrowsers\\tmp_snapshot.py\""
], capture_output=True, text=True)
```

## 关键陷阱

1. **stdin被MCP占用**：MCP Server的stdin被JSON-RPC协议占用，不能用来传数据给SSH
2. **base64转义嵌套**：Python代码中的`\\\\`不能太多层，否则PowerShell解析时出错
3. **路径带空格**：`User Data`中间有空格，必须正确引用
4. **wait_until=networkidle超时**：抖店页面持续请求，改用`domcontentloaded` + `wait_for_timeout(8000)`
5. **page.title是方法**：Playwright的title()是方法不是属性

## server_ssh.py 核心结构

```python
from mcp.server import Server
from mcp.types import Tool, TextContent
import subprocess, base64, json

server = Server("doudian-rpa")

@server.tool("browser_snapshot")
async def browser_snapshot(shop_id: str = "shop_01", url: str = None) -> dict:
    target_url = url or "https://fxg.jinritemai.com/ffa/mshop/homepage/index"
    user_data = f"C:\\Users\\Administrator\\AppData\\Roaming\\DouDianBrowsers\\{shop_id}\\User Data"
    
    script = f'''
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(user_data_dir=r"{user_data}", headless=True)
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto("{target_url}", wait_until="domcontentloaded")
    page.wait_for_timeout(8000)
    title = page.title()
    screenshot_path = r"C:\\Users\\Administrator\\Pictures\\{shop_id}_snapshot.png"
    page.screenshot(path=screenshot_path)
    print(f"TITLE={title}")
    ctx.close()
'''
    # ... base64 + SSH执行 ...
```

## 7个Tool

| Tool | 功能 | 状态 |
|------|------|------|
| doudian_browser_snapshot | 截图+获取标题 | ✅ 验证通过 |
| doudian_cookie_keepalive | 12店保活 | ✅ 验证通过 |
| doudian_list_recordings | 列出录制脚本 | ✅ 验证通过 |
| doudian_record_login | 录制登录流程 | 待主人操作 |
| doudian_record_action | 录制抖店操作 | 待主人操作 |
| doudian_execute_script | 执行Python脚本 | 待条件 |
| trigger_uivision_macro | 触发Ui.Vision宏 | Ui.Vision未安装 |

## MCP连接稳定性

- MCP Server执行时间约45秒（Playwright启动慢）
- Hermes可能判定为超时
- 解决：等待55秒自动重试，或手动触发重连
- server_ssh.py由手动后台启动（PID 1512973），Hermes未自动接管

## 部署

- 代码：`~/.hermes/mcp-servers/doudian-rpa/server_ssh.py`
- 配置：`~/.hermes/config.yaml` → mcp_servers.doudian-rpa
- 临时脚本路径：`C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\tmp_snapshot.py`
- 截图路径：`C:\Users\Administrator\Pictures\{shop_id}_snapshot.png`
