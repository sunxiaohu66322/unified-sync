---
name: douyin-chat-analyzer
version: 1.2
description: Telegram聊天端抖音视频分析 - 检测聊天中的抖音链接，自动执行豆包分析+Windows下载+STT字幕+DeepSeek合并，在聊天框输出完整内容
trigger:
  - 用户发送抖音链接
  - 用户说"分析视频"/"提取视频内容"/"看看这个视频"
  - 包含 douyin.com 的任何消息
files:
  - ~/douyin-chat-analyzer/chat_analyzer.py
  - ~/douyin-chat-analyzer/health_check.py
  - D:\SimonApp\douyin-downloader\download_video.py
---

# 抖音视频聊天分析 Skill v1.0

## 概述

在Telegram聊天中检测到抖音链接后，自动执行完整分析流程：

```
用户发送链接 → Hermes检测 → chat_analyzer.py (Linux)
                          ↓ 并行
              ① 豆包AI分析（Linux SSH，~25s）
              ② Windows下载+STT（SSH触发 download_and_stt.py → J:\抖音视频\）
                          ↓ 汇合
              ③ SCP拉字幕文件（几KB，不再拉视频）
              ④ DeepSeek合并（~3s）
                          ↓
              ⑤ Telegram聊天输出完整分析结果
```

## 触发方式

用户发送以下内容时**必须**触发（铁律，不可遗漏）：

### 链接特征（任一匹配即触发）
- 任何包含 `douyin.com` 或 `v.douyin.com` 的URL
- 抖音分享文案格式：`X.XX XXX:/ MM/DD XX@XXX :XXpm` + 末尾 `复制此链接，打开Dou音搜索`
  - 例：`2.51 EhO:/ 03/03 U@L.Wz :1pm ... https://v.douyin.com/PtwJos3TMAc/ 复制此链接，打开Dou音搜索，直接观看视频！`
- 分享文案中的抖音链接（自动提取第一个）

### 口令触发
- 说"分析视频"、"提取视频内容"、"看看这个视频"

**关键**：只要聊天消息中出现 `v.douyin.com`，无论上下文是什么，都必须激活本技能执行双通道并行分析。

## 使用流程

### 自动触发（Telegram聊天）
1. 用户在Telegram发送抖音链接
2. Hermes检测到链接 → 自动调用 chat_analyzer.py
3. 全程在聊天框内展示进度：
   - `[并行] 启动豆包分析 + Windows下载`
   - `[豆包] 完成，N字符内容`
   - `[下载] 视频路径: J:/抖音视频/...`
   - `[STT] 完成，N字符字幕`
   - `[合并] DeepSeek完成`
4. 最终输出完整分析结果（标题/摘要/逐字稿/画面文字/亮点）

### 手动调用（开发调试）
```bash
cd ~/douyin-chat-analyzer
# 只传URL
python3 chat_analyzer.py <抖音URL>
# 传URL + 原始分享文案（推荐，豆包识别率更高）
python3 chat_analyzer.py <抖音URL> "<完整分享文案含链接>"
# 传URL + 原始文案 + 输出文件
python3 chat_analyzer.py <抖音URL> "<完整分享文案>" <输出JSON路径>
```

**重要**：豆包需要看到完整的分享文案+链接才能识别视频，单独发短链接它不认。Hermes调用时必须把用户发的原始文本（含前缀文案+链接）作为raw_text参数传入。

## 组件说明

### chat_analyzer.py（Linux端编排器）
- 路径: ~/douyin-chat-analyzer/chat_analyzer.py
- 职责: URL检测 → 并行调度 → 结果合并 → 格式化输出
- 并行策略: threading同时运行豆包+下载，完成后串行STT+合并
- 日志: ~/douyin-chat-analyzer/chat_analyzer.log

### download_and_stt.py（Windows端下载+STT一体化，2026-05-14新增）
- 路径: D:\SimonApp\douyin-downloader\download_and_stt.py
- 职责: 接收URL → 下载视频到J:\抖音视频\ → 调用本地STT(Whisper) → 输出字幕文件到同目录
- 优势: 下载和STT都在Windows端完成，不需要SCP拉视频到Linux做STT
- 输出: JSON格式到stdout，含 video_path + subtitle_path（字幕文件几KB）
- 依赖: download_video.py的下载逻辑 + Windows本地Whisper STT

### download_video.py（Windows端下载器，旧版，仅下载）
- 路径: D:\SimonApp\douyin-downloader\download_video.py
- 职责: 接收URL → API获取详情(a_bogus签名) → 下载到J:\抖音视频\
- 依赖: config.ini中的Cookie、abogus.py（可选）
- 输出: JSON格式到stdout
- ⚠️ 已被 download_and_stt.py 替代，不再单独使用

## 关键参数

| 参数 | 值 | 说明 |
|------|-----|------|
| 豆包超时 | 180s | 含SSH连接+等待回复 |
| 下载超时 | 180s | SSH命令执行超时 |
| STT超时 | 600s | 轮询+识别 |
| 视频保存 | J:\抖音视频\作者\标题.mp4 | Windows本地 |
| STT服务 | 127.0.0.1:9977 | Linux本地（Whisper） |
| 合并模型 | DeepSeek-chat | API格式简单稳定 |

## 豆包提示词

```
请参考这个抖音视频的音频和字幕，原文提取完整内容，不要概括不要省略。
同时列出画面文字和高赞评论。请用中文回答。
```

## 输出格式（DeepSeek合并后）

```markdown
## 视频标题
[标题]

## 内容摘要
[100字内的摘要]

## 逐字稿/字幕
[完整内容]

## 画面文字
[所有可见文字]

## 亮点分析
[3-5个亮点]
```

## 任务轮排

豆包任务可以排队轮排，不抢占。
如果RPA正在使用Windows浏览器资源，下载任务等待即可。

## 并行策略（关键设计）

豆包分析 + Windows下载 **同时并行执行**：
- 豆包：~25s（SSH到Linux，解析视频内容）
- 下载+STT：~90s（Windows下载 → J:\抖音视频\ → Linux STT）
- 合并：~3s（DeepSeek）
- 总计：~93s（比串行节省25s）

豆包先完成后，**等待STT完成再合并**（下载是最长路径）。

## 文本合并：DeepSeek（非MiniMax）

> MiniMax API（`sk-cp-Rt95...`）认证格式不兼容（返回1004错误），已改用DeepSeek。

**DeepSeek配置**：
- API Key：`sk-c50990bd4d7a451bb3505e32d7d1ee66`
- Endpoint：`https://api.deepseek.com/chat/completions`
- Model：`deepseek-chat`

**合并Prompt**：3信息源（豆包分析 + 字幕 + 元数据）→ 结构化报告

## 故障处理

1. **豆包失败**: 继续下载和STT，用"[豆包调用失败: 原因]"占位
2. **下载失败**: 跳过STT，用"[视频未下载]"占位，继续合并
3. **STT失败**: 用"[STT失败: 原因]"占位，继续DeepSeek合并
4. **DeepSeek失败**: 降级为豆包+字幕直接拼接输出

## 关键踩坑：STT服务与requests不兼容

STT服务（gevent）对Python requests库返回502，但curl和http.client返回200。
- ❌ `requests.get("http://127.0.0.1:9977/")` → 502
- ✅ `curl http://127.0.0.1:9977/` → 200
- ✅ `http.client.HTTPConnection` → 200

**根因**：requests的连接池keep-alive机制与STT的gevent服务器不兼容。
**修复**：
- chat_analyzer.py的stt_transcribe改用http.client
- health_check.py改用curl检测
- douyin_downloader_main.py的check_stt_available()和stt_transcribe_file()改用urllib.request
- STT开机自启：Windows计划任务STT_AutoStart（AtStartup+AtLogon，pythonw无窗口）

## 自检系统

- **脚本**: `~/douyin-chat-analyzer/health_check.py`
- **Cron**: 每12小时（job_id: 781d7a1a9944）
- **检测**: 豆包登录态 + Windows下载脚本 + STT服务 + DeepSeek API
- **故障日志**: `fault_history.json`（保留100条）
- **状态快照**: `health_status.json`
6. **非公开视频(~5-6%)**: 豆包返回"无法访问/非公开/已删除"且重试1次仍如此 → 告知用户该视频非公开，不继续重试
7. **视频链接404/已删除**: 短链接重定向到douyin.com返回404 → 降级为web搜索视频标题关键词 → 从CSDN/博客园等平台提取文字稿 → 输出整理后内容。搜索词提取：从分享文案中提取标题关键词（去掉标签和链接），搜索格式如 `"标题关键词" CSDN`
### STT跨节点文件不可访问: 视频下载到Windows `J:\抖音视频\` 但STT服务在Linux(9977)。chat_analyzer.py尝试两个路径：Windows原始路径 + `/mnt/hdd/抖音视频/`。如果Linux没有挂载Windows的J盘（SMB/NFS），STT会报"视频文件不可访问"。**解决**：代码已实现SCP fallback——先SSH到Windows把视频复制到`C:\Users\Administrator\`简单路径，再SCP拉取到Linux `/tmp/douyin_videos/`，最后清理Windows临时文件。这样避免了SCP无法处理中文路径+反斜杠的问题（2026-05-13修复验证通过）。

## 自检系统（每12小时Cron）

Cron ID: `781d7a1a9944`，每12小时自动运行 `health_check.py`，检查四个通道连通性。

### ⚠️ 健康检查盲区（2026-05-13 发现）
`health_check.py` 只检查组件存在性和连通性，**不测试端到端数据流**。2026-05-13 实测：
- 4个通道全部报OK（豆包登录态✅、Windows脚本✅、STT✅、DeepSeek✅）
- 但实际端到端完全失败（豆包字段名不匹配、ConfigParser崩溃、import拼写错）
**根因**：health_check只验证"脚本存在"/"API可达"，不验证"数据能正确流通"。
**改进建议**：health_check应做一次真实的端到端小测试（用测试URL跑完整流程），检查返回数据结构是否与预期匹配。

### health_check.py（自检脚本）
- 路径: ~/douyin-chat-analyzer/health_check.py
- 检查项: 豆包登录态、Windows下载脚本、STT服务、DeepSeek API
- 输出: `health_status.json`（当前状态）、`fault_history.json`（故障历史，保留最近100条）、`health_check.log`（运行日志）
- 故障时记录到 `fault_history.json` 并返回 exit code 1，全部正常返回 0
- Cron只做检测和汇报，不尝试修复

### 自检设计原则
主人要求：这个技能每天几乎都要用，依赖外部软件配合，不维护好到时候用就浪费时间。所以：
- 12小时自检一次，保持连通性
- 故障历史日志记录高频故障点，方便快速定位
- 发现异常时汇报但不自动修复（避免误操作破坏登录态等）

## ⛔ 铁律：先检查服务是否在运行，不要重复造轮子

**在执行任何视频分析流程前，必须先检查Windows上的抖音下载器和STT服务是否在运行。** 如果没运行，启动它们（schtasks /Run 或 Start-Process），不要自己手动下载/转码/提取字幕。

检查命令：
```bash
ssh Administrator@192.168.0.107 "Get-Process douyin,douyin_guard,pythonw -ErrorAction SilentlyContinue | Select-Object ProcessName,Id; netstat -ano | findstr :9977"
```

启动命令：
```bash
# 启动STT（如果没有监听9977）
ssh Administrator@192.168.0.107 "schtasks /Run /TN STT_AutoStart"
# 启动抖音下载器（如果没有douyin.exe进程）
ssh Administrator@192.168.0.107 "schtasks /Run /TN DouyinDownloader_AutoStart"
```

## ⛔ 铁律：先跑完技能再分析（2026-05-14 主人纠正）

**不管什么分享内容，必须先把这个技能跑完——两个端的内容获取完，合并在一起，获得最终内容以后再说其他的。**

禁止行为：
- ❌ 跳过技能直接用自己知识分析视频内容
- ❌ 豆包失败就放弃，不尝试STT字幕
- ❌ 拿到部分结果就开始评论，不等完整流程结束

正确流程：
1. 视频下载（Windows端）
2. STT字幕提取（Linux端）
3. 豆包分析（或字幕文本发给豆包）
4. 合并输出最终内容
5. **然后**才能基于最终内容做评论/分析

## 豆包无法直接访问抖音链接（2026-05-14 确认）

豆包网页版**不能**直接打开抖音链接分析视频内容，会回复"无法直接访问抖音外部链接"。
- ❌ `doubao_client.py "请分析这个视频 https://v.douyin.com/xxx/"` → 豆包说无法访问
- ✅ 先下载视频→STT提取字幕→把字幕文本发给豆包分析

降级策略：
1. 优先：STT字幕文本 + 提示词发给豆包分析
2. 次选：用Hermes直接分析STT字幕文本（豆包不可用时）

## doubao_client.py 已知Bug（2026-05-14 修复）

### Bug1: 命令行模式缺少connect()调用
直接命令行运行 `doubao_client.py "问题"` 时，代码跳过connect()直接调send_and_wait()，导致"未连接"错误。
**修复**：在send_and_wait之前添加connect()+load_cookies()+check_login()流程，与ask()方法一致。

### Bug2: textarea.type()长文本超时
`textarea.type(prompt, delay=20)` 逐字输入，2094字符需要42秒，超过Playwright默认30秒超时。
**修复**：改用 `textarea.fill(prompt)` 一次性填充 + `textarea.press("Enter")` 发送。

### Bug3: headless模式登录态丢失
GUI模式因GPU初始化失败时降级到headless，但headless下Cookie不生效，页面显示登录按钮。
**症状**：日志显示 `logged_in: False, reason: login_btn_visible`，然后进入"置顶窗口+提示音"死循环。
**临时方案**：headless不可用时，跳过豆包，用STT字幕+Hermes直接分析。
**根因待修**：需要解决GPU初始化问题让GUI模式正常启动，或修复headless Cookie持久化。

## 已知陷阱

### chat_analyzer.py 调用 doubao_client.py 不能传 --timeout
`doubao_client.py` 的 argparse 不支持 `--timeout` 参数。`chat_analyzer.py` 的 `call_doubao()` 曾传了该参数导致 `error: unrecognized arguments`。已修复（注释掉），但若重新编写调用代码时注意只传 `--input-json` 和 `--output-json`。

### doubao_client.py 输出字段是 "result" 不是 "reply"（2026-05-13 修复）
`doubao_client.py` JSON输出格式为 `{"status":"success", "result":"...", "url":"...", "prompt":"..."}`。
`chat_analyzer.py` 之前用 `data.get("reply", "")` 读取，永远返回空字符串。
**正确读法**：`data.get("result", "") or data.get("reply", "")`（兼容两种格式）。
同时 `data.get('len', 0)` 也是错的——doubao_client.py 不写 `len` 字段，应改为 `len(reply)` 计算。

### 豆包链接格式铁律（2026-05-13 修复）
豆包需要看到**完整的分享文案+链接**才能识别视频内容。如果只传提取后的短链接（如`https://v.douyin.com/xxx/`），豆包会说"无法直接访问抖音外部链接"。
**正确做法**：把用户发的原始文本（含前缀文案如`2.51 EhO:/ 03/03 ...`+链接+`复制此链接...`）原样传给豆包，后面追加提示词。
**错误做法**：只提取URL单独传给豆包。
代码实现：`call_doubao(url, raw_text=raw_text)`，有raw_text时用`f"{raw_text}\n\n{DOUBAO_PROMPT}"`，否则降级为`f"{DOUBAO_PROMPT} 链接：{url}"`。

### SCP中文路径问题（2026-05-13 修复）
SCP无法直接处理Windows中文路径+反斜杠（如`J:\抖音视频\作者\视频.mp4`），会报"No such file or directory"。
**修复**：三步法——①SSH到Windows把文件Copy-Item到`C:\Users\Administrator\`简单路径 ②SCP从简单路径拉取到Linux `/tmp/douyin_videos/` ③清理Windows临时文件。
**注意**：`/mnt/hdd/`是Linux本地磁盘，不是SMB挂载，不能用来访问Windows J盘。

### time.time()-time.time() 耗时计算 bug（2026-05-13 修复）
`call_doubao()` 中 `time.time()-time.time()` 永远=0。正确做法：在subprocess.run之前 `t0 = time.time()`，完成后 `time.time()-t0`。

### doubao_client.py 需要先 --check 确认连接
直接调用 doubao_client.py 可能因 CDP 未连接返回 None。若遇到"未连接"错误，先跑 `--check` 让它初始化浏览器和Cookie，再正式调用。

### STT服务对Python HTTP客户端返回502（必须用curl）
STT服务（gevent服务器，端口9977）对 `requests` 和 `urllib` 的请求返回 HTTP 502，但 `curl` 返回 200。根因未确认（可能是gevent对Python HTTP库默认header的处理差异）。**自检脚本和任何检测STT的代码必须用 `subprocess.run(["curl", ...])` 而不是 `requests.get()`**。详细排查记录见 [references/stt-502-bug.md](references/stt-502-bug.md)。视频链接404降级方案见 [references/video-404-fallback.md](references/video-404-fallback.md)。

## 日志

~/douyin-chat-analyzer/chat_analyzer.log
~/douyin-chat-analyzer/health_check.log
~/douyin-chat-analyzer/fault_history.json

## MCP调用路径（2026-05-15 新增，推荐）

Hermes在Linux端现在有MCP工具可直接调用三源合一分析，无需手动编排SSH命令：

**MCP Server**: `~/doubao/douyin_mcp_server.py`（已注册在 `~/.hermes/config.yaml` 的 `douyin-analyze` 条目）

| MCP工具 | 参数 | 说明 |
|---------|------|------|
| `douyin_analyze` | share_text, mode="full" | 三源合一：豆包+STT字幕+综合分析 |
| `douyin_subtitle` | url | 仅获取字幕（SSH→Windows下载+STT） |
| `douyin_check` | 无 | 检查豆包登录态+Windows下载器+STT |

**Windows端CLI**: `D:\SimonApp\douyin-downloader\douyin_cli.py`（SSH调用入口）
- `--check` → 健康检查
- `<url>` → 下载+STT，返回JSON

**核心脚本**: `~/doubao/douyin_analyze.py`（16,890 bytes，三源合一核心分析脚本）

**与chat_analyzer.py的关系**：两者功能重叠，chat_analyzer.py是早期Telegram端实现，douyin_analyze.py是MCP化重构版。MCP路径更简洁（Hermes直接调MCP工具），chat_analyzer.py路径更灵活（可命令行直接跑）。长期应统一到MCP路径。

详见 `doubao-ask` 技能的 [三源合一实现参考](references/tri-source-analysis-2026-05-15.md)。

## 两个入口并存

两个入口并存，核心流程复用：
- **MCP端（推荐）**: Hermes通过douyin-analyze MCP工具调用 → douyin_analyze.py → 三源合一输出
- **聊天端**: 用户在Telegram发送链接 → chat_analyzer.py → 聊天框内输出
- **GUI端**: 用户在抖店下载器软件内输入链接 → GUI内输出（已完成）

## 日志

~/douyin-chat-analyzer/chat_analyzer.log
