# 抖音下载器 V3.8 部署记录

## 项目信息

- **源码**: github.com/yanruying/douyin-downloader
- **修改版位置**: D:\SimonApp\douyin-downloader\douyin_downloader_main.py
- **启动脚本**: D:\SimonApp\douyin-downloader\抖音下载器-单链接+批量+自动Cookie.bat
- **桌面快捷方式**: 桌面\抖音下载器-单链接+批量+自动Cookie.lnk（可钉任务栏）
- **版本**: V3.8 (单链接下载+语音识别+自动Cookie+Playwright拦截)
- **V3.4备份**: D:\SimonApp\douyin-downloader\douyin_downloader_main_v34_backup.py (159KB)
- **Linux端源码**: /tmp/douyin-downloader/抖音主页作品下载.py (175KB)

## V3.8 变更（相比V3.7）

### 1. Cookie获取改为纯手动（V3.8关键修改）

**用户原话**："cookie获取不需要自动，我自己手动点击不碍事的，别搞错了"

V3.7的自动检测登录态cookie（sid_guard/sessionid/passport_auth_status等）在扫码登录过程中就会触发——抖音在用户扫码但尚未完成确认时就设置了这些cookie，导致还没点"获取"就自动获取了55个cookie。

**V3.8修复**：删除所有自动检测，只保留页面内绿色"确认已登录，提取Cookie"按钮。用户必须手动点击此按钮才会提取Cookie。

### 2. fetch_single_aweme 改用 Playwright 拦截（V3.8关键修改）

V3.7的 `fetch_single_aweme` 用 requests 直接调 `aweme/detail` API，但抖音API需要 `a_bogus` 签名参数（由浏览器端JS动态生成），requests请求返回空body（content-length: 0）。

**V3.8修复**：双策略——
1. **策略1（优先）**：Playwright headless打开视频页面 → `page.on('response')` 拦截 `aweme/v1/web/aweme/detail` API响应 → 浏览器自动带签名
2. **策略2（降级）**：requests直接调API（需要Cookie含msToken，可能仍失败）

```python
def fetch_single_aweme(session, aweme_id, cookie):
    # 策略1：Playwright拦截
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=['--disable-blink-features=AutomationControlled'])
        context = browser.new_context(user_agent='...')
        # 注入Cookie
        if cookie:
            cookie_list = [{'name': n, 'value': v, 'domain': '.douyin.com', 'path': '/'} 
                          for n, v in (item.split('=', 1) for item in cookie.split(';') if '=' in item)]
            context.add_cookies(cookie_list)
        page = context.new_page()
        aweme_detail = [None]
        def handle_response(response):
            if 'aweme/v1/web/aweme/detail' in response.url:
                data = response.json()
                if data.get('status_code') == 0 and data.get('aweme_detail'):
                    aweme_detail[0] = data['aweme_detail']
        page.on('response', handle_response)
        page.goto(f'https://www.douyin.com/video/{aweme_id}', wait_until='domcontentloaded', timeout=15000)
        page.wait_for_timeout(3000)
        browser.close()
        if aweme_detail[0]:
            return aweme_detail[0]
    # 策略2：requests降级
    ...
```

### 3. 启动器体系（V3.7已建立）

三种启动方式：
1. BAT: `D:\SimonApp\douyin-downloader\抖音下载器-单链接+批量+自动Cookie.bat`
2. 桌面.lnk: `抖音下载器-单链接+批量+自动Cookie.lnk`（可右键→固定到任务栏）
3. PythonLauncher: 已注册到"常用"组

## V3.7 功能清单（仍保留）

### 单链接下载

- 输入框 `video_url_edit`：粘贴抖音视频链接或分享文本
- 按钮 `single_download_btn`（绿色）：下载单个视频/图集
- 核心函数链：`extract_aweme_id_from_url()` → `fetch_single_aweme()` → `extract_media_links_from_aweme()` → Worker.`fetch_and_download_single()`
- 支持短链接（v.douyin.com/xxx）和标准链接（douyin.com/video/123456）
- 支持图集（/note/xxx）
- 支持直接粘贴分享文本（自动提取URL，去除中文后缀）

### Cookie自动获取（Playwright）

- 设置窗口新增 `cookie_auto_btn`（橙色，"Cookie自动获取（推荐）"）
- `cookie_hint_label`：状态提示
- 核心函数：`fetch_cookies_with_playwright(timeout=120)`
  - 自动启动Edge浏览器访问 douyin.com
  - 在页面注入绿色"确认已登录，提取Cookie"按钮 + 倒计时提示
  - **V3.8**：只认用户点击确认按钮，不再自动检测cookie
  - 提取完整Cookie（含msToken/ttwid/__ac_nonce等动态令牌）
- 信号机制：`cookie_fetch_success` / `cookie_fetch_error`（Qt类属性信号，线程安全更新UI）
- 依赖：`pip install playwright` + `playwright install msedge`

### STT语音识别集成

- 集成了 jianchang512/stt 的API（本地 127.0.0.1:9977）
- GUI新增控件：stt_file_edit/stt_browse_btn/stt_lang_combo/stt_model_combo/stt_format_combo/stt_btn
- 核心函数：check_stt_available() / stt_transcribe_file() / save_subtitle() / Worker.stt_recognize_file()

## 关键Bug修复记录

### Bug 1: fetch_single_aweme 函数定义丢失（死代码）

**症状**：单链接下载点击后报 `NameError: name 'fetch_single_aweme' is not defined`

**根因**：函数体被粘贴到了 `fetch_cookies_with_playwright` 的 `return result` 之后，缺少 `def` 行，缩进不对，变成死代码。

**教训**：在大型Python文件中粘贴代码时，必须确认函数定义头存在、缩进正确、不在return之后。

### Bug 2: pyqtSignal 定义位置错误

**症状**：Cookie自动获取按钮点击后，信号emit不触发回调

**根因**：信号被定义在 `__init__` 中作为实例属性，但Qt要求信号必须是类属性。

**修复**：移到类级别 `cookie_fetch_success = QtCore.pyqtSignal(str)`

### Bug 3: Cookie登录检测误判（V3.8最终修复）

**症状**：扫码登录过程中，还没点"获取"就自动获取了Cookie

**根因演化**：
- V3.7初版：msToken+cookie>=15 → 未登录也有，误判
- V3.7修复1：只检测sid_guard/sessionid/passport_auth_status → 扫码过程中就设置了，仍误判
- V3.8最终：删除所有自动检测，只保留手动点击确认按钮

**用户原话**："cookie获取不需要自动，我自己手动点击不碍事的，别搞错了"

### Bug 4: 跨线程信号发射方式不可靠

**症状**：Playwright成功获取Cookie后，UI仍卡在"获取中..."

**根因**：`QMetaObject.invokeMethod` 在PyQt中经常静默失败

**修复**：直接用 `self.cookie_fetch_success.emit(value)` — PyQt信号本身就是线程安全的

### Bug 5: 短链接解析不完整

**症状**：粘贴 `v.douyin.com/xxx` 短链接无法提取视频ID

**修复**：新增 `/share/video/(\d+)` 模式 + 手动跟踪重定向 + 分享文本自动提取URL

### Bug 6: aweme/detail API返回空（V3.8新增）

**症状**：单链接下载报"获取视频详情失败，Cookie可能无效或视频不存在"

**根因**：抖音 `aweme/detail` API需要 `a_bogus` 签名参数（浏览器端JS动态生成），requests请求缺少签名返回空body（content-length: 0）

**修复**：用Playwright打开视频页面拦截API响应，浏览器自动带签名。requests方式作为降级。

## 抖音反爬技术要点

### 为什么手动粘贴Cookie失败

抖音的API不仅校验Cookie本身，还会校验：
- **msToken**：动态令牌，每次请求不同，只能通过真实浏览器环境获取
- **ttwid**：设备标识
- **__ac_nonce** / **__ac_signature**：反爬签名
- **a_bogus**：API请求签名（最关键！），由浏览器端JS动态生成，requests无法生成
- **浏览器指纹**：webdriver检测、AutomationControlled特征

### Playwright拦截方案（V3.8）

用Playwright打开视频页面，拦截浏览器自己发出的API请求响应：
1. `page.on('response')` 监听包含 `aweme/v1/web/aweme/detail` 的URL
2. 浏览器自动处理a_bogus签名、Cookie、指纹
3. 从响应中提取 `aweme_detail` 数据

**优势**：不需要逆向a_bogus签名算法，浏览器自动处理一切
**劣势**：每次查询需要启动浏览器实例，比requests慢3-5秒

### 短链接解析链

```
用户粘贴: "4.35 Y@m.dn wsr:/ ... https://v.douyin.com/1mQ7nY5c0uQ/ 复制此链接..."
  ↓ re.search(r'https?://[^\s<>"\']+', raw_input) + 去除末尾中文
URL: https://v.douyin.com/1mQ7nY5c0uQ/
  ↓ 302重定向
iesdouyin.com/share/video/7632770343203847355/...
  ↓ 302重定向
douyin.com/video/7632770343203847355?...
  ↓ 正则 /video/(\d+)
aweme_id: 7632770343203847355
```

### PyInstaller打包程序逆向技巧

V3.7封装版(exe)的源码提取方法：
1. 用 `pyinstxtractor` 解包exe → `PYZ.pyz_extracted/` 目录
2. `.pyc` 文件无法直接反编译（Python 3.11的marshal格式与dis模块不兼容）
3. **有效方法**：用 `marshal` 加载pyc，递归遍历 `co_consts` 提取字符串常量：

```python
import marshal, types
with open('api.pyc', 'rb') as f:
    f.read(16)  # skip header (magic+flags+timestamp+size)
    code = marshal.load(f)
def dump_strings(co, indent=0):
    for c in co.co_consts:
        if isinstance(c, str) and len(c) > 3:
            print(' ' * indent + repr(c))
        elif isinstance(c, types.CodeType):
            print(' ' * indent + f'[func: {c.co_name}]')
            dump_strings(c, indent + 2)
dump_strings(code)
```

这能提取出API URL、参数名、错误消息等关键信息，足以理解程序逻辑。

## Cookie登录检测的教训（V3.8总结）

| 检测方式 | 可靠性 | 问题 |
|----------|--------|------|
| msToken + cookie>=15 | ❌ | 未登录页面也有msToken和15+个cookie |
| DOM检测登录元素 | ❌ | 页面结构不稳定 |
| sid_guard/sessionid等 | ❌ | 扫码过程中就设置了，用户还没点确认就触发 |
| **用户手动点击确认按钮** | ✅ | 唯一可靠方式 |

**结论**：抖音的Cookie登录检测无法自动化，必须让用户手动确认。

## STT API 接口

```
POST http://127.0.0.1:9977/api
Content-Type: multipart/form-data

参数:
  file: 音视频文件（multipart上传）
  language: zh/en/ja/ko/fr/de/ru/es
  model: tiny/base/small/medium/large-v3/large-v3-turbo
  response_format: text/json/srt

返回:
  {"code": 0, "msg": "ok", "data": "字幕内容字符串"}
  {"code": -1, "msg": "错误描述", "data": null}
```

## 依赖

- Python 3.11.9 (C:\Python311)
- PyQt6
- requests
- openpyxl
- playwright（Cookie自动获取 + 单链接Playwright拦截）
- STT服务需先启动：F:\stt-20250805\start.exe

## 部署踩坑

1. SCP直接写D盘路径失败 → 先SCP到C:\Users\Administrator\再用Python shutil.copy2移动
2. New-Item -ItemType Directory 可能静默创建同名文件 → 先Remove-Item再New-Item
3. Copy-Item/cmd copy对D盘路径可能失败 → 用python shutil.copy2替代
4. 启动GUI进程可能导致MCP Bridge断连 → SSH不受影响
5. 中文文件名"抖音主页作品下载.py"通过SCP传输会乱码 → 重命名为douyin_downloader_main.py
6. win_copy (WinRM) 可直接传到D盘，无需SCP中转
7. 部署后必须在Windows端做语法检查 `python -c "import py_compile; py_compile.compile('douyin_downloader_main.py', doraise=True)"`
8. BAT文件不能钉到Windows任务栏 → 创建.lnk快捷方式（可以钉）
