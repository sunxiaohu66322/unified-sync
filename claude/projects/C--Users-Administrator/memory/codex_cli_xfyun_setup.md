---
name: codex-cli-xfyun-setup
description: Codex CLI对接讯飞MaaS Coding API的完整方案：codeproxy代理+Windows Terminal启动+隐藏窗口
metadata: 
  node_type: memory
  type: project
  originSessionId: fc9eda11-67b3-4596-a3d7-50860e7891f5
---

Codex CLI (v0.130.0) 对接讯飞 MaaS Coding API 完整方案

**核心问题**：Codex CLI 0.130.0 只支持 Responses API (wire_api=responses)，讯飞只支持 Chat Completions API，不兼容。

**解决方案**：@codeproxy/cli 本地代理，将 Chat Completions 转换为 Responses API。

**配置文件**：
- `~/.codex/config.toml` — provider=codeproxy, base_url=http://localhost:15432/v1, wire_api=responses
- `~/Desktop/start_codeproxy.vbs` — VBS脚本无窗口启动codeproxy
- `~/Desktop/Codex CLI.bat` — 先启动VBS代理，再在Windows Terminal里打开Codex

**关键参数**：
- codeproxy: `--upstream-format openai-chat --base-url "https://maas-coding-api.cn-huabei-1.xf-yun.com/v2/chat/completions" --port 15432`
- 环境变量: `OPENAI_API_KEY`（旧版codex不认自定义env_key，统一用这个）
- Windows Terminal路径: `G:\Microsoft.WindowsTerminal_1.21.3231.0_x64\terminal-1.21.3231.0\WindowsTerminal.exe`

**Why**: 讯飞无Responses API，Codex新版不支持chat wire_api，降级不可取
**How to apply**: 启动Codex前必须先运行codeproxy代理，端口15432
