# 三源合一深度分析实现 (2026-05-15)

## 架构

```
抖音分享文案（原封不动）
    ├──→ 豆包（原文发送）→ 豆包理解内容
    ├──→ 提取URL → SSH→Windows douyin_cli.py → 下载+STT → 字幕原文
    └──→ Hermes综合理解 → 三源合并输出
```

## 文件清单

| 文件 | 位置 | 作用 |
|------|------|------|
| douyin_analyze.py | ~/doubao/ | Linux端核心分析脚本，三源合一 |
| douyin_mcp_server.py | ~/doubao/ | MCP Server (3工具)，供Hermes直接调用 |
| douyin_cli.py | D:\SimonApp\douyin-downloader\ (Windows) | SSH调用入口，封装process_single_url() |
| douyin_client.py | ~/doubao/ | 豆包CDP客户端（已有） |
| douyin_downloader_core.py | D:\SimonApp\douyin-downloader\ (Windows) | 下载+STT核心函数（已有） |

## Windows端CLI (douyin_cli.py)

SSH直接调用，避免编码问题：
```bash
# 下载+STT
ssh Administrator@192.168.0.107 "cd /d D:\SimonApp\douyin-downloader && C:\Python311\python.exe douyin_cli.py <url>"
# 返回JSON: {success, subtitle, subtitle_path, video_path, metadata, stt_status}

# 健康检查
ssh Administrator@192.168.0.107 "cd /d D:\SimonApp\douyin-downloader && C:\Python311\python.exe douyin_cli.py --check"
# 返回JSON: {stt_available, cookie_valid, cookie_len, download_path}
```

关键：脚本内 `sys.stdout.reconfigure(encoding='utf-8')` 解决SSH中文编码问题。

## MCP工具 (douyin_mcp_server.py)

3个工具，stdio模式：

1. **douyin_analyze(share_text, mode="full")** — 三源合一分析
   - mode: "full" | "subtitle_only" | "doubao_only"
   - ⛔ share_text必须原封不动传入，禁止只提取URL

2. **douyin_subtitle(url)** — 仅获取字幕
   - 输入URL，SSH→Windows下载+STT

3. **douyin_check()** — 检查服务状态
   - 豆包登录态 + Windows下载器 + STT

## Hermes配置

config.yaml中注册：
```yaml
douyin-analyze:
  args:
  - /home/simon/doubao/douyin_mcp_server.py
  command: python3
  connect_timeout: 30
  env:
    DISPLAY: ":1"
  timeout: 180
```

## 豆包调用方式

豆包客户端支持JSON模式：
```bash
cd ~/doubao && DISPLAY=:1 python3 doubao_client.py --input-json input.json --output-json output.json
```

douyin_analyze.py内部调用豆包时：
- 构建input.json: `{"prompt": "原封不动的分享文案", "url": ""}`
- 读取output.json: `{"status": "success/error", "result": "豆包回复"}`
- 豆包客户端内部会把url拼到prompt里（如果url非空），但这里url留空因为分享文案已包含链接

## 输出格式

```
============================================================
抖音视频深度分析报告
============================================================

【视频信息】
  标题: xxx
  作者: xxx

【豆包理解】
  豆包对视频内容的解读...

【字幕原文】
  STT提取的完整字幕（超5000字截断）...

【综合分析】
  基于三源的可信度评估...

============================================================
```

## 踩坑记录

1. **SSH中文编码**：直接SSH执行Python输出中文会乱码。解决：脚本内`sys.stdout.reconfigure(encoding='utf-8')`
2. **SCP上传.py文件**：需要UTF-8编码，Linux→Windows SCP默认OK
3. **cookie_valid=False但cookie_len=7809**：验证逻辑可能有问题，但不影响实际下载功能
4. **豆包不能直接访问抖音链接**：但豆包能通过分享文案中的乱码识别码+标题搜索定位视频，所以必须原封不动发送
5. **MCP timeout设180秒**：豆包回复+Windows下载+STT全流程可能较慢
