---
name: douyin-downloader
version: 1.0
description: 抖音视频下载器（开源版V3.8+）的维护、调试和功能开发——API签名、音轨修复、Cookie管理、单链接下载
trigger: 用户提到抖音下载器、douyin-downloader、视频下载、aweme API、a_bogus签名时
---

# 抖音视频下载器

位置：`D:\SimonApp\douyin-downloader\douyin_downloader_main.py`（Windows 3号节点）
启动：`D:\SimonApp\douyin-downloader\启动.pyw`（pythonw，无黑框）
配置：`D:\SimonApp\douyin-downloader\config.ini`（含cookie字段）
签名库：`D:\SimonApp\douyin-downloader\abogus.py`（来自 Evil0ctal/Douyin_TikTok_Download_API, Apache 2.0）
依赖：`pip install gmssl`（abogus.py需要）
桌面快捷方式：`G:\Users\Administrator\Desktop\DouyinDownloader.lnk`（指向pythonw.exe+主脚本，不是.pyw）

## 抖音API关键知识

### 两种API对比

| API | 用途 | 需要签名 | Cookie |
|-----|------|---------|--------|
| `aweme/v1/web/aweme/post/` | 用户作品列表（批量下载用） | ❌ 不需要 | ✅ 需要 |
| `aweme/v1/web/aweme/detail/` | 单个视频详情 | ⚠️ **必须a_bogus签名** | ✅ 需要 |

**注意**：单链接下载场景下`aweme/detail` **必须使用a_bogus签名**。不带签名时API返回空body。批量下载场景（主页作品列表）可能无需签名，但单视频场景签名是必须的。

### User-Agent必须携带（关键回归陷阱！）

`fetch_single_aweme()` 请求抖音API时**必须带User-Agent**。不带UA时抖音返回HTTP 200但body为空（Content-Length: 0）。

**症状**：Cookie有效、a_bogus签名正确，但 `fetch_single_aweme()` 返回None。

**修复**：headers构造必须包含User-Agent：
```python
headers = {
    'User-Agent': USER_AGENT,  # 必须有！否则空body
    'Referer': 'https://www.douyin.com/',
}
if cookie:
    headers['Cookie'] = cookie
```

**调试经验**：单链接下载必须用a_bogus签名。如果返回空body，检查：1）签名是否正确生成 2）Cookie是否有效 3）**User-Agent是否携带** 4）视频是否已删除 5）**abogus import是否拼写正确**。

### ⚠️ abogus import拼写陷阱（2026-05-13 发现）
`download_video.py` 中 `from abroadus import ABogus` 多了个 `r`，应为 `from abogus import ABogus`。
`abroadus` 模块不存在，ImportError被except捕获后走无签名降级路径，API返回空body。
**症状**：Cookie有效、User-Agent已带，但 `fetch_aweme()` 返回None → "无法获取视频详情"。
**验证**：`python -c "from abogus import ABogus; print('OK')"` 应输出OK。
**注意**：脚本中有 `try/except ImportError` 包裹，import失败不会报错而是静默降级，极难发现。

### a_bogus签名用法

**单链接下载（fetch_single_aweme）必须使用a_bogus签名！** 抖音aweme/detail API对单视频查询强制要求签名，无签名返回空body（Content-Length: 0）。

```python
from urllib.parse import urlencode, quote
from abogus import ABogus

params = {
    'device_platform': 'webapp',
    'aid': '6383',
    'channel': 'channel_pc_web',
    'aweme_id': str(aweme_id),
    'pc_client_type': '1',
    'version_code': '170400',
}
params_str = urlencode(params)
bogus = ABogus()
a_bogus = bogus.get_value(params_str)
a_bogus_encoded = quote(a_bogus, safe='')
api_url = f'https://www.douyin.com/aweme/v1/web/aweme/detail/?{params_str}&a_bogus={a_bogus_encoded}'
```

**当前实现**：代码中已内置abogus导入和自动签名，`fetch_single_aweme()`优先使用签名，空body时自动重试带签名。

### 视频URL结构（最关键！）

抖音API返回的 `aweme_detail.video` 包含两种视频URL：

| 字段 | 音轨 | 用途 |
|------|------|------|
| `video.download_addr.url_list[0]` | ✅ 有音轨 | **必须优先使用** |
| `video.bit_rate[].play_addr.url_list[0]` | ❌ 无音轨 | 降级备选 |

**致命陷阱**：`bit_rate[].play_addr` 是纯画面流，没有音轨！`download_addr` 才是完整音画视频。
`bit_rate[]` 里的 `download_addr` 字段全部为 None，只有顶层 `video.download_addr` 有值。

正确提取逻辑：
```python
# 优先 download_addr（有音轨）
download_addr = video_info.get('download_addr', {})
download_urls = download_addr.get('url_list', []) if download_addr else []
if download_urls:
    return download_urls[0]
# 降级 bit_rate 最高码率 play_addr（无音轨）
bit_rate_list = video_info.get('bit_rate', []) or []
if bit_rate_list:
    best = max(bit_rate_list, key=lambda x: x.get('bit_rate', 0))
    return best.get('play_addr', {}).get('url_list', [])[0]
```

### Cookie格式转换（自动，V3.8+）

用户粘贴浏览器插件导出的JSON数组格式Cookie，程序自动转换。**两个转换点**：

1. **保存时**（`save_settings`）— `convert_cookie_json_to_string()` 自动检测并转换
2. **加载时**（`load_config`）— 兜底处理，万一ini里还是JSON格式

**核心函数** `convert_cookie_json_to_string()`：
- 输入JSON数组 `[{name,value,...},...]` → 输出 `name=value; name=value` 字符串
- 输入已经是字符串格式 → 原样返回
- **保留所有Cookie字段**，不做过滤（之前的essential白名单过滤太严导致丢失Cookie）
- 跳过name或value为空的条目

```python
def convert_cookie_json_to_string(cookie_input):
    text = cookie_input.strip()
    if '=' in text and not text.startswith('[') and not text.startswith('{'):
        return text  # 已经是字符串格式
    parsed = json.loads(text)
    if isinstance(parsed, list):
        parts = [f"{c['name']}={c['value']}" for c in parsed if c.get('name') and c.get('value')]
        return '; '.join(parts) if parts else cookie_input
    return cookie_input
```

**configparser多行陷阱**：config.ini中cookie是多行JSON数组，`configparser.ConfigParser`无法解析多行值。`_extract_cookie_from_ini_raw()`从原始文件提取cookie JSON作为兜底。

## Cookie管理

### Cookie来源优先级

1. **浏览器插件导出JSON**（推荐）— Cookie Editor等插件导出JSON数组，粘贴到Cookie框自动转换
2. **Playwright自动获取**（备选）— 点"Cookie自动获取"按钮，手动登录后自动提取
3. **config.ini持久化**（主路径）— 从ini文件读取并自动转换格式

### 关键Cookie字段

| Cookie名 | 作用 | 必要性 |
|----------|------|--------|
| sessionid | 登录态 | 必须 |
| sid_guard | 登录态 | 必须 |
| uid_tt | 用户标识 | 必须 |
| ttwid | 设备标识 | 必须 |
| passport_csrf_token | CSRF | 必须 |
| __ac_signature | 签名 | 推荐 |
| odin_tt | 设备标识 | 推荐 |
| n_mh | 安全标识 | 推荐 |
| UIFID | 指纹 | 推荐 |

### configparser无法解析多行cookie JSON（关键陷阱！）
### configparser无法解析多行cookie JSON（关键陷阱！）
config.ini中cookie是多行JSON数组格式，`configparser.ConfigParser` **无法解析多行值**，会抛出`ParsingError`。

**症状**：应用启动时cookie为空，所有API调用返回空body或失败。

**修复**：`_extract_cookie_from_ini_raw()`从原始文件提取cookie JSON作为兜底。`load_config()`在cp.read()失败时自动回退。

### configparser % 字符导致 InterpolationSyntaxError（2026-05-13 发现）
Cookie值包含URL编码的 `%` 字符（如 `%22`, `%5B`），`configparser.ConfigParser` 把 `%` 当作插值语法解析，抛出 `InterpolationSyntaxError: '%' must be followed by '%' or '('`。

**症状**：`load_cookie()` 返回空字符串，所有API调用因无cookie返回"无法获取视频详情"。

**修复**：将 `configparser.ConfigParser()` 改为 `configparser.RawConfigParser()`。RawConfigParser不做插值处理，cookie原样返回。
**注意**：`download_video.py` 中有两处 ConfigParser 调用（`load_cookie()` 函数内的 `cp = configparser.ConfigParser()`），都要改。只改import不改调用处无效。

**Cookie格式转换**：JSON数组必须转为`name=value; name=value`字符串格式才能用于requests header。直接传多行JSON会报`Invalid leading whitespace in header value`错误。转换由`convert_cookie_json_to_string()`自动完成，保留所有Cookie字段（不做白名单过滤）。

### Cookie自动获取陷阱

- 不要用自动检测登录状态（误触发）——只保留用户手动点击按钮触发
- Playwright headless模式会被抖音检测到验证码
- 复用Edge用户Profile也会触发验证码
- 最可靠方式：浏览器插件导出JSON → 粘贴

## URL解析

### 支持的输入格式

1. 纯链接：`https://v.douyin.com/EzIWBXiuuow/`
2. 标准链接：`https://www.douyin.com/video/7632770343203847355`
3. 分享文本：`4.12 06/07 MJi:/ a@a.nQ 一口气看完... https://v.douyin.com/JswbFRVKv64/ 复制此链接，打开Dou音搜索...`
4. 主页分享：`长按复制此条消息，打开抖音搜索，查看TA的更多作品。 https://v.douyin.com/EzIWBXiuuow/`

### 解析流程（三步增强）

1. **直接匹配** — 用4种正则模式直接扫描输入字符串：
   - `/video/(\d+)` — 标准视频页
   - `/note/(\d+)` — 图集页
   - `modal_id=(\d+)` — discovery格式
   - `aweme_id=(\d+)` — API参数格式

2. **分享文本提URL** — 如果直接匹配失败（用户粘贴的是分享文案而非纯链接），用 `_extract_first_url()` 提取第一个抖音URL，然后重复步骤1 + 3：
   ```python
   def _extract_first_url(text):
       url_pattern = r'https?://[^\s<>"\']+'   # 字符类内引号不转义！
       urls = re.findall(url_pattern, text)
       for url in urls:
           url = url.rstrip('.,;:!?\'"、。；：！？』"')
           if 'douyin.com' in url:
               return url
       return None
   ```

3. **跟踪重定向** — 对短链接/纯URL执行 `requests.get(allow_redirects=True)`，从最终URL提取aweme_id

**致命陷阱**：字符类 `[]` 内的 `"` 不需要反斜杠转义，写成 `[^\s<>\"]` 会导致 Python 语法错误（unmatched `]`）。正确写法是 `[^\s<>"\']` 或 `[^\s<>"]`。

### 重定向陷阱

短链接重定向后URL格式可能是：
- `https://www.douyin.com/video/7632770343203847355` — 标准
- `https://www.douyin.com/discovery?modal_id=7632770343203847355` — discovery格式
两种都要能匹配aweme_id。

## 反爬与检测

| 方法 | 结果 |
|------|------|
| requests直接调aweme/detail（无签名） | HTTP 200, body为空 |
| requests直接调aweme/detail（有a_bogus） | ✅ 正常返回 |
| requests请求视频页面HTML | 返回JS反爬脚本（`_$jsvmprt`） |
| Playwright headless | 触发验证码 |
| Playwright + Edge Profile | 触发验证码 |
| Playwright headed + stealth | 触发验证码 |

**结论**：不要尝试用Playwright绕过反爬，用a_bogus签名调API是唯一可靠方案。

### CDN下载陷阱（最关键！）

**下载视频时请求必须带Cookie**，否则抖音CDN返回无音轨版本！

原因：抖音CDN根据请求是否带Cookie决定返回有音轨还是无音轨版本。API返回的URL本身没问题，但请求时没带Cookie就变无音轨。

修复位置：`download_single_file` 函数，必须从session中复制headers（含Cookie）用于下载：
```python
# 复用session中的完整headers（含Cookie）
s = session  # 已设置好Cookie的session
with s.get(url, headers=download_headers, stream=True, timeout=30) as r:
    ...
```

错误方式（无音轨）：
```python
# 用不含Cookie的headers下载
headers = {'User-Agent': USER_AGENT, 'Referer': 'https://www.douyin.com/'}
# 没有Cookie → CDN返回无音轨版本！
requests.get(url, headers=headers, ...)
```

## 凭据文件

API Key等敏感信息统一存放在下载器目录的 `credentials.json`：

```json
{
    "xunfei": {
        "api_key": "your-key",
        "api_secret": "your-secret",
        "base_url": "https://maas-coding-api.cn-huabei-1.xf-yun.com/v2",
        "model": "astron-code-latest"
    },
    "doubao": {
        "chat_url": "https://www.doubao.com/chat/",
        "cookie_file": "doubao_cookies.json"
    },
    "stt": {
        "api_url": "http://127.0.0.1:9977"
    }
}
```

加载方式：
```python
CREDENTIALS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'credentials.json')
with open(CREDENTIALS_FILE, 'r', encoding='utf-8') as f:
    creds = json.load(f)
```

## 完整自动化流水线

下载完成后自动执行（三段式）：

```
下载完成 → STT字幕(.srt) → 豆包逐字稿(.txt) → 讯飞整合 → 视频说明.md
```

**触发条件**：在设置中勾选"自动获取豆包逐字稿"（`auto_doubao=True`）

### 第1段：STT字幕识别
- 服务：`http://127.0.0.1:9977`（本地STT服务）
- 文件：`xxx.srt`（SRT格式时间轴字幕）
- 逻辑：`download_addr` URL带Cookie请求下载 → 上传STT → 生成字幕

### 第2段：豆包逐字稿
- 服务：豆包网页版浏览器自动化
- 文件：`xxx_逐字稿.txt`
- 流程：Playwright打开豆包 → 注入Cookie → 输入提示词+视频链接 → 等待回复完成 → 提取回复内容
- Cookie保存：`doubao_cookies.json`（首次需手动登录，后续自动复用）
- 等待回复策略：监听"停止生成"按钮消失 + 内容稳定3次（每次3秒间隔），超时10分钟

### 第3段：讯飞智能整合
- API：讯飞星火API（OpenAI兼容格式）
- 文件：`xxx_视频说明.md`
- 逻辑：读取STT字幕 + 豆包逐字稿 → 调用星火大模型 → 生成结构化视频说明
- 整合策略：STT校验豆包准确性，保留语气词，标注AI幻觉内容

### 豆包提示词（v3折中版，已校正）

当前提示词：`请参考这个抖音视频的音频和字幕，原文提取完整内容，不要概括不要省略。同时列出画面文字和高赞评论。`

设计依据：豆包原生支持视频链接解析，提示词太复杂反而干扰输出。
- "参考音频和字幕，原文提取"触发豆包原生视频解析能力
- "不要概括不要省略"防止AI自行删减
- 后半句补充画面文字和评论需求

如需调试提示词：先手动在豆包网页测试不同提示词格式，确认稳定输出后再更新代码。
备选：极简版`该链接为一个短视频，请参考视频的音频部分和字幕，帮我提取文案完整内容，原文提取。`

## 豆包自动化 — CDP直连方式（v4, 2026-05-07 更新）

### BrowserClaw Bridge 不适用

BrowserClaw Bridge 的 Playwright MCP 使用独立Chromium实例，**没有豆包登录态**，无法分析视频内容。

**正确方式**：CDP直连（端口9222）连接已登录Chrome Profile。

详细方案见 `references/doubao-automation-cdp.md`，核心流程：

```
1. Chrome以 --remote-debugging-port=9222 --user-data-dir=<Profile> 启动（必须schtasks /IT在Session 1！）
2. Python通过SSH在3号执行，连接 127.0.0.1:9222 的CDP WebSocket
3. 发送抖音链接 → 豆包返回完整逐字稿（9991字符已验证）
```

### 已部署脚本

`C:\\Users\\Administrator\\AppData\\Roaming\\DouDianBrowsers\\doubao_auto.py` (v4)

### CDP方案状态（已废弃）

> **⚠️ CDP直连方案（v4）已放弃（2026-05-13）**
> 
> 原因：用户Chrome运行56个进程，新Chrome实例加入已有进程忽略CDP参数，无法独立开端口。CDP命令已废弃，不要使用 doubao_auto.py。
> 
> **当前方案**：Linux SSH JSON模式（见上方"Linux SSH JSON模式"章节）

### 豆包自动化 — Playwright持久化方案（v5, 2026-05-11）

> **⚠️ v5 Playwright方案已废弃（2026-05-13）**
> 
> 原因：Playwright在Linux headless模式下浏览器配置复杂，Cookie注入不稳定，已转向Linux SSH JSON模式。

~~**Linux端脚本**：`/tmp/doubao/doubao_linux.py`（v5，headless + 代理）~~
~~**Windows端脚本**：`D:\\SimonApp\\douyin-downloader\\doubao_lite.py`（v2，Playwright独立Chromium+Cookie注入，**已验证可用**）~~
~~**Windows端辅助脚本**：`D:\\SimonApp\\douyin-downloader\\ask_doubao.py`（封装doubao_lite.py，接受URL参数）~~
~~**Cookie文件**：`D:\\SimonApp\\douyin-downloader\\doubao_cookies.json`（27条Cookie，2026-05-12验证有效）~~

### 豆包自动化 — Linux SSH JSON模式（v4, 2026-05-13）✅ 当前方案

> **架构**：Windows → SSH(simon@192.168.0.194) → Linux ~/doubao/doubao_client.py --input-json --output-json
> **验证结果（2026-05-13）**：
> - SSH连接：✅ `paramiko SSH OK`
> - 豆包JSON模式：✅ `status=success, len=1154, time=23s`
> - 端到端测试（抖音家具店铺）：✅ 2204字
> - 端到端测试（Claude视频分析）：✅ 1154字符

**Linux端脚本**：`~/doubao/doubao_client.py`
- JSON输入模式：`--input-json input.json --output-json output.json`
- JSON包含：`url`、`prompt`
- JSON输出：`status`、`len`、`reply`、`title`

**调用方式**：
```python
import paramiko

def call_doubao(url, prompt, timeout=180):
    ssh = paramiko.SSHClient()
    ssh.connect('192.168.0.194', username='simon', password='...', timeout=10)
    input_json = json.dumps({'url': url, 'prompt': prompt})
    # 写input文件 → SSH执行 → 读output文件 → 返回JSON
```

**豆包Prompt模板**：
```
请参考这个抖音视频的音频和字幕，原文提取完整内容，不要概括不要省略。
同时列出画面文字和高赞评论。请用中文回答。
```

**豆包可直接访问抖音短链接**（已验证2026-05-13）：不需要提前解析aweme_id，豆包能直接分析 `v.douyin.com/xxx` 短链接。

### 文本合并：MiniMax → DeepSeek（关键决策，2026-05-13）

> **MiniMax API认证格式不兼容，已改用DeepSeek。**

MiniMax API（`sk-cp-Rt95...`）调用返回 `{"base_resp":{"retcode":1004}}`，认证失败。原因：MiniMax API的Key格式与标准OpenAI兼容格式不同，Direct神州API可能需要特殊Header。

**解决方案**：改用DeepSeek API（`sk-c50990bd4d7a451bb3505e32d7d1ee66`），endpoint `https://api.deepseek.com/chat/completions`，model `deepseek-chat`。

**DeepSeek合并Prompt**（3信息源合并，结构化输出）：
```
你是一个视频内容整合助手。以下是同一视频的三个信息源：

【信息源1：豆包AI分析】
{adoub_content}

【信息源2：视频字幕/逐字稿】
{subtitle_content}

【信息源3：视频元数据】
{metadata}

请整合三个信息源，生成结构化的视频分析报告：

## 标题
[从元数据或豆包回复中提取]

## 内容摘要
[100字内]

## 逐字稿/字幕
[完整字幕内容，如有]

## 画面文字
[所有可见文字]

## 亮点分析
[3-5个亮点]

要求：真实准确，不虚构内容；字幕原文保留，不省略；三个信息源互补验证。
```

**合并策略**：
- 豆包分析 ~25s + 下载+STT ~90s，并行执行
- 豆包先完成后，等待STT完成再合并
- 任意源失败时降级输出（不阻断）

**V5核心改进（vs V4）**：
1. **持久化登录态**：用`launch_persistent_context`替代`browser.new_context()`+Cookie注入，登录一次保持数天
2. **Linux端运行**：headless模式+代理（`http://127.0.0.1:7890`），不依赖Windows端浏览器
3. **验证码转人工**：检测到CAPTCHA→弹Windows端Edge→主人手动处理（不要试图绕过！）
4. **代理必须显式传**：Playwright不继承环境变量代理，必须`proxy={"server": "..."}`

**关键发现**：
- Chrome检测已有实例：新Chrome进程发现已有Chrome运行时，作为新窗口加入已有进程，`--remote-debugging-port`被忽略
- `check_login` v1误判：登出页面也有textarea，`hasLoginBtn: false`不能作为登录依据。正确判断：`loginBtnCount === 0 && !hasLogoutParam && hasSessionCookie`
- **输入框类型**：`textarea`（不是contenteditable）
- **Cookie 4天过期**：当前Cookie（2026-05-07）已过期，需重新登录。⚠️ Cookie文件expires时间戳不可靠——服务器端session ~4天过期，远短于Cookie expires字段值，必须用check_login()判断
- **CAPTCHA是AI不回复的根因**：不是账号被限，不是指纹检测，是触发了图片验证码

详细代码和DOM结构见 `references/doubao-automation-playwright.md`

### 核心参数（已修正）

| 参数 | 值 | 备注 |
|------|-----|------|
| Chrome CDP端口 | 9222 | |
| Profile目录 | `D:\SimonApp\douyin-downloader\chrome-profile` | |
| 输入框 | `[contenteditable="true"]` | **不是textarea！** 豆包用contenteditable div |
| 输入方式 | `document.execCommand('insertText')` | **不能**用`el.value=`，不触发React事件 |
| 回复完成标志 | `[class*=message-action-bar]` 可见 | 8个按钮 |
| 回复提取 | `[class*="markdown-body"]` 最后一个可见 | **不是**message-content！ |

### 关键陷阱

- **CDP僵尸连接**：点击复制按钮后CDP WebSocket卡死，所有命令超时。**不要用复制按钮！** 用evaluate提取markdown-body
- **Chrome Session**：必须用`schtasks /IT`在Session 1启动，否则主人看不到窗口无法扫码登录
- **不要自动重启Chrome**：重启=丢失登录态，ensure_chrome只警告不重启
- **f-string不能有反斜杠**：提前处理message_js变量，用%格式化注入JS

### 新配置字段（V3.8+）

| 字段 | 作用 | 持久化 |
|------|------|--------|
| `auto_stt_after_download` | 单链接下载后自动触发STT字幕识别 | config.ini `[main]` |
| `subtitle_save_path` | 字幕保存目录（留空则保存到视频同目录） | config.ini `[main]` |

**UI入口**：设置窗口 → 勾选"单链接下载后自动进行STT字幕识别" + 填写字幕保存路径。

**自动STT流程**（V3.8+，默认开启）：
- **单链接下载**：`fetch_and_download_single` 下载完成后，对.mp4文件自动调用 `on_stt_recognize`
- **批量下载**：`on_batch_download_finished` 所有文件下载完成后，统一对所有.mp4做STT
- STT服务不可用时静默跳过，不弹错误

**字幕保存逻辑**：`save_subtitle(content, video_path, format, subtitle_dir='')` — 优先使用传入的 `subtitle_dir`，其次用 config 中的 `subtitle_save_path`，最后回退到视频同目录。

**下载路径锁死**：下载路径硬编码为 `J:\抖音视频`，设置界面路径框只读+浏览按钮隐藏。下载时按博主名自动建子文件夹 `J:\抖音视频\博主名\`。
- Cookie文件：`doubao_cookies.json`（与下载器同目录）
- 首次运行：弹出浏览器 → 用户手动登录 → bc.cookies()自动保存
- 后续运行：bc.add_cookies(saved_cookies) 自动注入
- Cookie过期：自动检测登录按钮 → 触发重新登录流程

### 豆包问答流程（v4 — Linux端JSON模式，2026-05-13验证通过）

**架构**：Windows → SSH(simon@192.168.0.194) → Linux ~/doubao/doubao_client.py --input-json --output-json

**验证结果（2026-05-13）**：
- SSH连接：✅ `paramiko SSH OK`
- 豆包JSON模式：✅ `status=success, len=1154, time=23s`
- 端到端测试（抖音家具店铺）：✅ 2204字
- 端到端测试（Claude视频分析）：✅ 1154字符

**Windows端SSH封装类**：`doubao_ssh_client.py`（D:\SimonApp\douyin-downloader\）
```python
from doubao_ssh_client import DoubaoSSHClient
client = DoubaoSSHClient()
result = client.call_doubao(url, prompt, timeout=180)
# result = {"status": "success", "len": N, "reply": "...", "title": "..."}
```

**Linux端脚本**：`~/doubao/doubao_client.py`
- JSON输入模式：`--input-json input.json --output-json output.json`
- JSON包含：`url`、`prompt`
- JSON输出：`status`、`len`、`reply`、`title`

**⚠️ 关键发现（2026-05-13）**：
- 豆包**可以直接**访问抖音短链接并分析视频内容（已验证）
- 旧版方案（关键词搜索）已废弃，改为直接URL分析

**端到端流程**：
```
用户发链接 → Hermes识别 → SSH到Linux → 豆包分析 → 返回结果 → 回传用户
```

**任务轮排规则**：如果RPA正在用豆包，等它做完再执行。任务可以排队轮排，不需要抢占。

**Cookie保活**：Cookie约4天过期，需定期检查。`doubao_lite_v3.py` 的 `check_login()` 会自动检测，`save_cookies()` 在每次成功登录后刷新Cookie文件。

**SSH编码陷阱**：Windows SSH返回中文内容时UTF-8解码失败（`'utf-8' codec can't decode byte`），解决方案：
1. **方案A**：写.py脚本文件到Windows，脚本内`sys.stdout.reconfigure(encoding='utf-8')`，然后SSH执行脚本
2. **方案B**：PowerShell base64编码 `[Convert]::ToBase64String([IO.File]::ReadAllBytes(path))` → Linux端`base64 -d`解码
3. **方案C**：`cmd /c` 执行Python脚本，输出直接通过SSH管道（本方案实测可行，中文正常显示）
4. **方案D**：结果保存到文件 → PowerShell base64读取 → Linux端解码（doubao_ask.py采用此方案）

详细v3改进和编码陷阱见 `references/doubao-v3-improvements.md`

**WinRM当前不可用**（2026-05-12）：端口5986不监听，所有远程操作必须走SSH。

### 回复提取策略
1. evaluate() — JS精准提取最后一条AI回复（`[class*="markdown"]`等选择器）
2. snapshot() — 从refs中提取文本（降级方案）

### STT字幕识别（简化版 V3.8+）

**界面变化**：主界面STT区域的语言/模型/格式下拉框已用`.hide()`隐藏（保留控件供代码引用，但不可见）。全部使用固定参数：
- 语言: `zh`（中文，默认）
- 模型: `base`（当前默认，速度更快）
- 格式: `srt`（字幕格式）

界面上只显示：字幕文件路径输入框 + 浏览按钮 + 开始识别按钮 + 复制字幕路径按钮。

### 复制字幕路径按钮

"开始识别"按钮右侧有一个灰色"复制字幕路径"按钮，点击后复制最近一次STT生成的字幕文件路径到剪贴板。

- 实例变量 `self._last_subtitle_path` 记录最近一次STT生成的字幕路径（正斜杠格式）
- 三个入口都会更新此变量：手动STT识别、单链接下载自动STT、批量下载自动STT
- 按钮方法 `on_copy_subtitle_path()`：有路径则复制到剪贴板并日志提示，无路径则提示"暂无字幕文件"
- 路径格式统一用正斜杠，如 `J:/抖音视频/某某博主/视频名.srt`

**字幕路径**：两个入口可配置（相同配置）：
1. 主界面"字幕路径"输入框（实时）
2. 设置窗口 → 字幕保存路径（持久化）

### STT字幕自动识别

下载完成后自动调用 `http://127.0.0.1:9977` 的STT服务识别字幕。

### API流程（三步）

```
1. POST /upload  →  上传视频文件，field名 'audio'，返回 {"code":0, "msg": "filename.mp4"}
2. POST /process →  提交识别任务，参数：language/zh, model=medium, data_type=srt, switch=on, isIndependent=on, wav_name=filename.mp4
3. POST /progressbar → 轮询进度（10秒间隔），返回 {"code":0, "data": 0.0~1.0}
4. POST /process（再次） →  获取识别结果，返回 {"code":0, "result": "SRT字幕文本"}
```

### Python调用示例

```python
import requests

def stt_transcribe_file(filepath, language='zh', model='medium', timeout=600):
    api = 'http://127.0.0.1:9977'
    # 1. 上传
    with open(filepath, 'rb') as f:
        r = requests.post(f'{api}/upload', files={'audio': f}, timeout=timeout)
    filename = r.json().get('msg', '')
    
    # 2. 提交识别
    requests.post(f'{api}/process', data={
        'language': language, 'model': model, 'data_type': 'srt',
        'switch': 'on', 'isIndependent': 'on', 'wav_name': filename
    }, timeout=10)
    
    # 3. 轮询进度
    import time
    for _ in range(timeout // 10):
        r = requests.post(f'{api}/progressbar', data={
            'language': language, 'model': model, 'data_type': 'srt',
            'switch': 'on', 'isIndependent': 'on', 'wav_name': filename
        }, timeout=10)
        if r.json().get('data') >= 1.0:
            break
        time.sleep(10)
    
    # 4. 获取结果
    r = requests.post(f'{api}/process', data={
        'language': language, 'model': model, 'data_type': 'srt',
        'switch': 'on', 'isIndependent': 'on', 'wav_name': filename
    }, timeout=30)
    return r.json()
```

### Edge CDP连接陷阱

```
msedge.exe --remote-debugging-port=9224 --remote-allow-origins=*
```

不加 → WebSocket handshake返回 `403 Forbidden - Rejected an incoming WebSocket connection from the http://127.0.0.1:9224 origin`。

## Windows节点操作

### MCP Bridge不稳定

`mcp_win_tools_win_*` 系列工具（MCP Bridge）经常报 `ClosedResourceError`。**优先用SSH作为备用通道**：

```bash
# SSH连接（稳定）
ssh Administrator@192.168.0.107 "命令"

# SCP传文件
scp local_file Administrator@192.168.0.107:"C:\\远程\\路径"
```

### PowerShell内联命令陷阱

通过MCP bridge执行PowerShell/CMD命令时，复杂Python命令会被转义破坏。**写脚本文件 + SSH执行**：

```bash
# 错误：命令被PowerShell转义破坏
mcp_win_tools_win_exec "python -c \"import ...\""

# 正确：写脚本文件，通过SSH执行
# 1. 写文件到 /tmp/script.py
# 2. scp 到 Windows
# 3. ssh Administrator@192.168.0.107 "python C:\\path\\script.py"
```

## Linux端MCP调用路径（2026-05-15 新增）

Linux端现在有MCP工具可直接调用下载+STT，无需手动SSH编排：

**Linux端MCP Server**: `~/doubao/douyin_mcp_server.py`（注册在 `~/.hermes/config.yaml` 的 `douyin-analyze` 条目）
- 3个工具：`douyin_analyze`(三源合一)、`douyin_subtitle`(仅字幕)、`douyin_check`(状态检查)

**Windows端CLI入口**: `D:\SimonApp\douyin-downloader\douyin_cli.py`（SSH调用入口）
- `--check` → 健康检查（stt_available, cookie_valid, download_path）
- `<url>` → 下载+STT，返回JSON（success, subtitle, video_path, metadata, stt_status）
- 脚本内 `sys.stdout.reconfigure(encoding='utf-8')` 解决SSH中文编码问题

**Windows端MCP Server**: `D:\SimonApp\douyin-downloader\douyin_mcp_server.py`（注册在 `C:\Users\Administrator\.claude\mcp.json`）
- 4个工具：`start_download`、`get_task_result`、`update_cookie`、`check_status`
- 供Claude Code在Windows端直接调用

**核心提取**: `douyin_downloader_core.py` 的 `process_single_url(url, config)` 函数（line 553）是下载+STT的核心纯函数，从3900行GUI代码中提取。

## 文件结构

```
D:\SimonApp\douyin-downloader\
├── douyin_downloader_main.py   # 主程序（V3.8+）
├── abogus.py                   # a_bogus签名算法
├── credentials.json            # 凭据文件（API Key等）
├── config.ini                 # 配置（含cookie，多行JSON格式）
├── doubao_cookies.json        # 豆包登录Cookie
├── 启动.pyw                   # pythonw启动器（无黑框，但不要用.lnk指向它！）
└── douyin_downloader_main_v34_backup.py  # V3.4备份
```

## 开机自启配置

抖音下载器需要在Windows重启后自动启动。当前有两个程序需要自启：

| 程序 | 自启方式 | 路径 |
|------|---------|------|
| douyin.exe（主程序） | 计划任务DouyinDownloader_AutoStart (At logon, 延迟1分钟) | `E:\program files (x86)\douyin\douyin.exe` |
| douyin_guard.exe（守护进程） | 计划任务DouyinGuard (At logon) | `E:\program files (x86)\douyin\douyin_guard.exe` |

**⚠️ 不要重复造轮子**：如果下载器没启动，应该让它启动（schtasks /Run 或 Start-Process），而不是自己重新下载视频、自己转码提取字幕。已有服务=基础设施，先检查服务状态→没启动就启动→需要开机自启就配置自启。

**检查服务是否运行**：
```bash
ssh Administrator@192.168.0.107 "Get-Process douyin,douyin_guard -ErrorAction SilentlyContinue | Select-Object ProcessName,Id"
```

**手动启动**：
```bash
ssh Administrator@192.168.0.107 "Start-Process 'E:\program files (x86)\douyin\douyin.exe' -WorkingDirectory 'E:\program files (x86)\douyin'"
```

## 桌面快捷方式

位置：`G:\Users\Administrator\Desktop\DouyinDownloader.lnk`

**重要**：快捷方式必须直接指向`C:\Python311\pythonw.exe`，参数传主脚本路径。**不要指向启动.pyw**——Python Launcher(py.exe)会误读中文文件名且可能用错误Python版本。

```
Target: C:\Python311\pythonw.exe
Arguments: D:\SimonApp\douyin-downloader\douyin_downloader_main.py
WorkingDir: D:\SimonApp\douyin-downloader
```
