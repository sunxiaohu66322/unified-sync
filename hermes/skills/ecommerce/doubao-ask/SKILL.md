---
name: doubao-ask
version: 4.0
description: 豆包问答技能 - 三源合一深度分析（豆包理解+STT字幕+综合分析）。给抖音链接或问题，豆包搜索回答+Windows下载字幕，返回合并结果。
trigger:
  - 用户发送抖音短链接
  - 用户要求问豆包
  - 用户要求搜索内容
  - 用户说"问豆包"/"让豆包查"
files:
  - ~/doubao/douyin_analyze.py
  - ~/doubao/doubao_client.py
  - ~/doubao/doubao_cookies.json
  - ~/doubao/logs/
  - D:\SimonApp\douyin-downloader\douyin_cli.py (Windows端)
---

# 豆包问答技能 v3.0

## ⛔ 豆包发送铁律（最高优先级！）

**用户发的抖音分享内容，必须原封不动全部发给豆包，禁止只提取URL！**

用户发的抖音分享文本格式通常是：
```
4.12 06/07 MJi:/ a@a.nQ 一口气看完... https://v.douyin.com/JswbFRVKv64/ 复制此链接打开Dou音搜索...
```

这种内容包含三个关键部分：
1. **乱码识别码**（如 `MJi:/ a@a.nQ`）——豆包用来定位视频的关键信息
2. **标题/描述文字**（如 "一口气看完..."）——豆包用来理解视频内容
3. **URL链接**（如 `https://v.douyin.com/JswbFRVKv64/`）——视频地址

**绝对禁止**只提取URL部分发送给豆包！丢掉乱码和标题，豆包就无法定位正确视频。

**正确做法**：把用户发的完整文本原封不动作为prompt发给豆包。

## 核心流程

```
用户发链接/问题 → Hermes识别内容 → 构造prompt → doubao_client.py → 豆包回答 → 回传用户
```

**构造prompt的规则**：
- 如果是抖音分享文本：原封不动全部发送，不加任何前缀后缀
- 如果是纯URL：可以加提示词如"请帮我分析这个抖音视频的内容和亮点"
- 如果是普通问题：直接发送问题

## 使用方式

### 1. 直接问豆包（任何问题）
```bash
cd ~/doubao && DISPLAY=:1 python3 doubao_client.py "你的问题"
```

### 2. 抖音链接分析
```bash
cd ~/doubao && DISPLAY=:1 python3 doubao_client.py "请帮我分析这个抖音视频的内容和亮点：https://v.douyin.com/xxxxx/"
```

### 3. 检查登录态
```bash
cd ~/doubao && DISPLAY=:1 python3 doubao_client.py --check
```

### 4. 触发登录（仅Cookie过期时使用）
```bash
cd ~/doubao && DISPLAY=:1 python3 doubao_client.py --login
```

## 关键参数

- **DISPLAY=:1** 必须指定VNC桌面（headed模式需要）
- **必须清除代理**：`unset HTTP_PROXY HTTPS_PROXY http_proxy https_proxy`，否则Chrome走代理导致 `ERR_PROXY_CONNECTION_FAILED`
- 默认等待180秒
- 日志路径 ~/doubao/logs/doubao_YYYYMMDD.log
- 结果保存 ~/doubao/logs/result_YYYYMMDD_HHMMSS.txt

## 两阶段等待机制（v3.0修复）

**v2.0根因**：发送消息后，`wait_reply` 立即检测到页面上已有的上一条回复的 action bar（6+按钮），误判为"回复完成"，返回了旧回复内容。

**v3.0根因**：阶段2进入条件 `text_len != before_last_md_len` 在新回复恰好与旧回复长度相同时永远为False，导致死循环。

**v3.0修复方案**：`send_message` 返回发送前的 `markdown-body` 数量（before_md_count），`wait_reply` 分两阶段：
1. **阶段1**：等待新回复出现（msg_count > before_msg_count 或 md_count > before_md_count），30秒超时
2. **阶段2**：等待新回复完成（md_count > before_md_count 确认有新AI回复 + 连续3次文本长度不变）
3. **防护**：连续5次extract_reply返回空则放弃

## 登录保险机制（v3.0）

### 核心原则
- **保护登录态**：尽量不碰浏览器，Cookie能复用就复用
- **万不得已才触发**：只有Cookie真的过期才走登录流程
- **不要主动破坏登录态来测试**

### 登录提示方案（Windows系统音效，通过SSH播放）

**核心原理**：豆包跑在Linux VNC上，VNC没有真实音频设备（null sink），所以提示音通过SSH让3号Windows播放系统音效。

**实现方式（v3简化版，无需PS1脚本）**：
```bash
# 直接用内联PowerShell，通过SSH在Windows播放系统音效+控制音量
ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no Administrator@192.168.0.107 \
  'powershell -Command "[Vol]::waveOutSetVolume([IntPtr]::Zero,'$stereo') | Out-Null; (New-Object Media.SoundPlayer \"C:\\Windows\\Media\\Alarm01.wav\").PlaySync()"'
```

- **音效文件**：`C:\Windows\Media\Alarm01.wav`（Windows自带，无需上传文件）
- **音量控制**：waveOutSetVolume API，从30%渐强到100%
- **每次播放**：设音量→PlaySync()→等待→音量+5%→循环
- **窗口置顶**：xdotool搜索"豆包"/"doubao"/"Chromium"并windowactivate

**Python实现**：
```python
def play_alert_windows(volume_percent=50):
    vol = int(max(0, min(100, volume_percent)))
    vol_raw = int(vol * 655.35)
    stereo = (vol_raw << 16) | vol_raw
    ps_cmd = (
        f"[Vol]::waveOutSetVolume([IntPtr]::Zero,{stereo}) | Out-Null; "
        f"(New-Object Media.SoundPlayer \\\"C:\\Windows\\Media\\Alarm01.wav\\\").PlaySync()"
    )
    subprocess.run(
        ["ssh", "-o", "ConnectTimeout=5", "-o", "StrictHostKeyChecking=no",
         "Administrator@192.168.0.107",
         f"powershell -Command \"{ps_cmd}\""],
        capture_output=True, timeout=15
    )
```

**绝对禁止**：
- ❌ 不要清空Cookie来测试登录流程
- ❌ 不要删除doubao_pw_profile里的浏览器数据
- ❌ 不要在登录态正常时触发--login
- ❌ 不要用复杂的PS1脚本，直接用内联PowerShell命令

## 结果校验规则

### 规则1：标题对不上 → 自动重新输入（最多1次）
豆包返回的内容如果和输入的标题/关键词明显对不上，说明页面残留了旧对话或访问了错误视频。
- **直接重新发送原始问题即可**，不需要在prompt里强调标题
- 最多重试1次，2次都不对就放弃
- 判断标准：用户输入的标题/视频描述 vs 豆包输出的内容明显不相关

### 规则2：非公开视频（5-6%概率）→ 不重试
约5-6%的抖音视频是非公开的，豆包网页版无法读取。
- 表现：豆包返回的内容和视频完全无关，且重试后仍然无关
- 处理：直接告诉用户"该视频非公开，豆包无法读取"，不要继续重试
- 注意：这种情况豆包网页版自己也读不了，不是本地问题

## 三源合一深度分析（v4.0 核心功能）

### 架构

```
抖音分享文案（原封不动）
    ├──→ 豆包（原文发送）→ 豆包理解内容
    ├──→ 提取URL → SSH→Windows douyin_cli.py → 下载+STT → 字幕原文
    └──→ Hermes综合理解 → 三源合并输出
```

### 脚本：~/doubao/douyin_analyze.py

**完整模式（豆包+字幕+综合分析）**：
```bash
cd ~/doubao && DISPLAY=:1 python3 douyin_analyze.py "0.02 VLw:/ :0pm o@q.Eu 07/07 标题... https://v.douyin.com/xxx/ 复制此链接..."
```

**仅字幕**：
```bash
cd ~/doubao && python3 douyin_analyze.py --subtitle-only "https://v.douyin.com/xxx/"
```

**仅豆包**：
```bash
cd ~/doubao && DISPLAY=:1 python3 douyin_analyze.py --doubao-only "分享文案..."
```

**检查服务状态**：
```bash
cd ~/doubao && python3 douyin_analyze.py --check
```

**JSON模式（供程序调用）**：
```bash
cd ~/doubao && DISPLAY=:1 python3 douyin_analyze.py --input-json input.json --output-json output.json
```

### 输出格式

```
============================================================
抖音视频深度分析报告
============================================================

【视频信息】
  标题: xxx
  作者: xxx
  时长: xxx

【豆包理解】
  豆包对视频内容的解读...

【字幕原文】
  STT提取的完整字幕...

【综合分析】
  基于三源的综合理解和可信度评估...

============================================================
```

### Windows端CLI

Windows端已部署 `D:\SimonApp\douyin-downloader\douyin_cli.py`，SSH直接调用：
```bash
ssh Administrator@192.168.0.107 "cd /d D:\SimonApp\douyin-downloader && C:\Python311\python.exe douyin_cli.py <url>"
ssh Administrator@192.168.0.107 "cd /d D:\SimonApp\douyin-downloader && C:\Python311\python.exe douyin_cli.py --check"
```

返回JSON：`{success, subtitle, subtitle_path, video_path, metadata, stt_status}`

### 关键依赖

- 豆包：Linux VNC DISPLAY=:1，Google Chrome headed模式
- Windows下载器：SSH→192.168.0.107，Python311，douyin_downloader_core.py
- STT服务：Windows 127.0.0.1:9977（需运行中）

## 抖音链接处理策略

⚠️ **豆包无法直接访问抖音链接**（2026-05-14 确认）。豆包网页版会回复"无法直接访问抖音外部链接"。

**但豆包能通过分享文案中的乱码识别码+标题定位视频！** 所以必须原封不动发送完整分享文案。

正确做法（三源合一）：
1. 原封不动发分享文案给豆包 → 豆包搜索定位视频 → 返回理解
2. 提取URL → Windows下载+STT → 字幕原文
3. 两源合并 + Hermes综合分析 → 完整报告

降级方案：
1. 豆包不可用：仅字幕+Hermes分析
2. Windows不可用：仅豆包理解
3. 双源不可用：告知用户服务暂不可用

## 与抖店RPA的轮排

当抖店RPA正在使用3号Windows浏览器时，豆包任务排队等待。
豆包跑在1号Linux，不与RPA冲突，可以并行。

## 日志

所有操作记录到 ~/doubao/logs/doubao_YYYYMMDD.log

## 浏览器引擎要求（2026-05-14 修复）

### ❌ snap Chromium — 不可用
snap Chromium在Playwright控制下会崩溃（`Target page, context or browser has been closed`），即使手动启动正常。
- `connect_over_cdp`方案：CDP接口返回正确URL，但Playwright连接后页面变成`chrome-error://chromewebdata/`
- `launch_persistent_context`方案：Chromium启动后几秒内崩溃（GPU进程异常）
- **结论**：snap Chromium与Playwright不兼容，不要使用

### ✅ Google Chrome — 稳定可用
```python
ctx = pw.chromium.launch_persistent_context(
    user_data_dir="/home/simon/doubao/doubao_pw_profile",
    executable_path="/usr/bin/google-chrome-stable",  # 必须指定
    headless=False,
    args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage", "--no-proxy-server"]
)
```

### 启动前必须做的事
1. **清除代理环境变量**：`os.environ.pop('HTTP_PROXY', None); os.environ.pop('HTTPS_PROXY', None)`
2. **加`--no-proxy-server`参数**：双重保险，防止Chrome走系统代理
3. **删除SingletonLock**：`rm -f ~/doubao/doubao_pw_profile/SingletonLock ~/doubao/doubao_pw_profile/SingletonSocket`，否则新Chrome实例无法启动
4. **杀残留进程**：`pkill -f "doubao_pw_profile"`，确保没有旧Chrome进程占用profile

### Cookie登录态注意事项
- Cookie存在≠自动登录：页面可能显示"登录"按钮，需要**点击登录按钮触发Cookie应用**
- 如果页面显示"已达使用上限"，说明Cookie存在但未生效，点击"登录"按钮即可自动登录（无需扫码）
- Cookie完全过期时需要VNC扫码重新登录
- `add_cookies()`必须在`page.goto()`之前调用才有效

## doubao_client.py 已知Bug（2026-05-14 修复）

### Bug1: 命令行模式缺少connect()调用
直接运行 `doubao_client.py "问题"` 时跳过connect()，导致"未连接"错误。
**修复**：send_and_wait之前添加connect()+check_login()。

### Bug2: textarea.type()长文本超时
`textarea.type(prompt, delay=20)` 逐字输入，长文本超过30秒超时。
**修复**：改用 `textarea.fill(prompt)` 一次性填充 + `textarea.press("Enter")`。

### Bug3: snap Chromium崩溃
snap Chromium在Playwright控制下崩溃（GPU进程异常+CDP协议不兼容）。
**修复**：改用Google Chrome（`executable_path="/usr/bin/google-chrome-stable"`）。

### Bug4: 系统代理导致ERR_PROXY_CONNECTION_FAILED
系统环境变量`HTTP_PROXY=http://127.0.0.1:7890`导致Chrome走不可用代理。
**修复**：启动前清除代理环境变量 + Chrome参数加`--no-proxy-server`。

### Bug5: SingletonLock阻止新Chrome实例
旧Chrome崩溃后留下`SingletonLock`/`SingletonSocket`文件，新实例无法启动。
**修复**：启动前删除`~/doubao/doubao_pw_profile/Singleton*`。

### Bug6: Cookie存在但未自动登录
页面显示"登录"按钮和"已达使用上限"，Cookie在但没生效。
**修复**：check_login()中检测到"已达使用上限"时，自动点击"登录"按钮触发Cookie应用。

### Bug7: send_and_wait阶段2死循环（2026-05-14 第三轮修复）
**根因**：阶段2进入条件 `text_len != before_last_md_len` 在新回复恰好与旧回复长度相同时永远为False，导致死循环。
- 场景：旧回复"中国的首都是北京。"（9字符），新回复也是9字符 → 条件不满足 → 阶段2永远不进入
- 日志特征：`消息框12个, markdown-body5个, 最后文本长度=9, 稳定=0/3` 无限循环
**修复**：
1. 去掉 `before_last_md_len` 和 `text_len != before_last_md_len` 门控
2. 阶段1确认新回复出现后（md_count > before_md_count），直接进入阶段2
3. 阶段2改用 `md_count > before_md_count` 确认"有新的AI回复"
4. 增加阶段1超时：30秒内无新回复则判定发送失败
5. 增加死循环防护：连续5次extract_reply返回空则退出
6. extract_reply增加调试日志（预览文本、bodies数量、class名）

### Bug8: 空prompt导致无限等待（2026-05-14 第三轮修复）
**根因**：JSON模式中如果prompt为空字符串，textarea.type("")不会触发Enter发送，消息不发出，阶段1永远等不到新回复。
**修复**：send_and_wait开头检查prompt是否为空，空则直接返回None。

### Bug9: DOM虚拟化导致md_count回落，阶段2死循环（2026-05-14 第四轮修复）
**根因**：豆包DOM虚拟化——对话变长时旧消息的markdown-body元素被移除（虚拟滚动），导致md_count从4回落到3，阶段2条件 `md_count > before_md_count` 永远不满足。
- 日志特征：`等待新markdown-body出现(md=4, before=3)` → `等待新markdown-body出现(md=3, before=3)` 回落
- 实际上新回复已在页面上（文本长度730），只是md_count计数不准
**修复**：
1. 阶段2改用 `new_reply_found` 标志，不再依赖 `md_count > before_md_count`
2. 阶段2增加三个分支：文本存在/文本未出现/文本消失（DOM重新渲染）
3. send_and_wait开头增加 `wait_for_selector` 等待SPA渲染完成（修复before_count=0问题）
4. JSON模式去掉多余的 `navigate_to` + `time.sleep(3)`（check_login已导航）

## 故障排查

- 找不到输入框：未登录，用 --login 触发登录
- 等待回复超时：豆包回复慢，增加timeout
- Cookie加载失败：文件损坏，重新登录保存
- Chromium启动失败：DISPLAY未设置，export DISPLAY=:1
- 提取到旧回复：before_count机制应已修复，如仍出现检查日志中"发送前已有N条回复"
- 提示音无声：检查SSH到3号Windows是否通，检查Windows音量是否静音
- `ERR_PROXY_CONNECTION_FAILED`：清除HTTP_PROXY/HTTPS_PROXY环境变量 + 加`--no-proxy-server`
- `Target page, context or browser has been closed`：snap Chromium不兼容，改用Google Chrome
- Chrome无法启动（SingletonLock）：删除profile目录下的Singleton*文件
- Cookie在但页面显示"登录"：点击登录按钮触发Cookie应用
- `chrome-error://chromewebdata/`：connect_over_cdp不兼容，改用launch_persistent_context

## 与douyin-chat-analyzer的关系

`douyin-chat-analyzer` 是早期Telegram端实现（chat_analyzer.py + DeepSeek合并），`doubao-ask` 是MCP化重构版（douyin_analyze.py + douyin_mcp_server.py）。两者功能重叠：
- **douyin-chat-analyzer**: Telegram触发，命令行编排，DeepSeek合并，更灵活
- **doubao-ask**: MCP工具触发，Hermes直接调MCP，更简洁

长期应统一到MCP路径（doubao-ask），douyin-chat-analyzer作为Telegram端入口保留但内部应调MCP工具。

## 参考文档

- [三源合一深度分析实现 2026-05-15](references/tri-source-analysis-2026-05-15.md) — 架构、文件清单、MCP工具、踩坑记录

- [抖in下载器增强方案](references/douyin-downloader-enhancement.md) — 豆包集成、MiniMax合并、分阶段实施计划
- [doubao_client.py Bug修复 2026-05-14](references/doubao-client-bugs-2026-05-14.md) — connect缺失、type超时、headless登录态丢失、抖音链接不可访问
- [doubao_client.py Bug修复 2026-05-14 第二轮](references/doubao-client-bugs-2026-05-14-r2.md) — snap Chromium崩溃→Google Chrome、代理ERR_PROXY_CONNECTION_FAILED、SingletonLock、Cookie未自动登录、调试方法论
