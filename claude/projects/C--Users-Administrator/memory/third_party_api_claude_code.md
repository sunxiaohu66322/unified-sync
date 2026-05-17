---
name: 第三方API接入Claude Code正确方案
description: 讯飞/DeepSeek等第三方API接入Claude Code的正确配置方式，避免重复踩坑
type: feedback
originSessionId: 1df164fa-1862-4ca0-81fb-662b011e62bc
---
**规则：第三方 Anthropic 兼容 API 接入 Claude Code，直接用 `ANTHROPIC_AUTH_TOKEN` 放真实 API Key，不需要代理。**

**Why：** 2026-05-05 帮 Simon 修复服务器 Claude Code 登录问题，绕了巨大弯路：
1. 先加 `ANTHROPIC_API_KEY` → 跳过 OAuth 但走错认证头（`x-api-key` vs `Authorization: Bearer`）
2. 写本地代理转换认证头 → 代理进程网络命名空间隔离，SSH 里跑的代理 Claude Code 连不上
3. 折腾 systemd/screen/nohup 各种方式启动代理 → 全部因网络隔离失败
4. 试 `CLAUDE_CODE_SIMPLE`、`apiKeyHelper`、`PROXY_MANAGED` 等各种 hack → 都不对

**正确方案：** 查第三方 API 官方文档！讯飞的配置模板就是：
```json
{
  "env": {
    "ANTHROPIC_AUTH_TOKEN": "真实的API Key",
    "ANTHROPIC_BASE_URL": "https://maas-coding-api.cn-huabei-1.xf-yun.com/anthropic",
    "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": 1,
    "API_TIMEOUT_MS": 600000,
    "ANTHROPIC_MODEL": "astron-code-latest",
    "ANTHROPIC_SMALL_FAST_MODEL": "astron-code-latest"
  }
}
```

**How to apply：**
1. 遇到第三方 API 接入问题，**第一步查官方文档**，不要猜
2. `ANTHROPIC_AUTH_TOKEN` = 真实 API Key（不是 `PROXY_MANAGED` 这种假值）
3. `ANTHROPIC_BASE_URL` = 第三方的 Anthropic 协议端点
4. 不需要本地代理、CC Switch、`ANTHROPIC_API_KEY`、`apiKeyHelper` 等任何额外组件
5. Linux 上 SSH session 启动的后台进程和交互进程可能在不同网络命名空间，`ss` 显示监听但连不上是典型症状
