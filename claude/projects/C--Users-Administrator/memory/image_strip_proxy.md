---
name: Image Strip Proxy
description: 本地代理服务，剥离 Claude Code 请求中的 image_url 内容块，解决讯飞 API 不支持图片的 400 错误
type: project
originSessionId: bc3bcd5c-2f76-4f3f-b91c-edf92ade0c87
---
# Image Strip Proxy — 图片剥离代理

## 问题背景

Claude Code CLI 在处理图片文件时，会自动将图片以 `image_url` 格式嵌入请求消息体发送给 API。讯飞（Xunfei）API 代理不支持 `image_url` 类型内容，返回 400 错误：

```
API Error: 500 Xunfei claude request failed
code: 10012, msg: EngineInternalError
message: Invalid content type. image_url is only supported by certain models
```

## 解决方案

在 Claude Code 和讯飞 API 之间部署一个本地代理，自动剥离请求中的 `image`/`image_url` 内容块，替换为占位文本后转发。图片识别需求通过 MiniMax MCP 独立处理，不受影响。

**请求链路**：
```
Claude Code → localhost:8080 (代理，剥离 image) → 讯飞 API
MiniMax MCP → 独立通道，图片识别不受影响
```

## 资产清单

| 文件 | 路径 | 说明 |
|------|------|------|
| 代理脚本 | `C:\Users\Administrator\image-strip-proxy\proxy.mjs` | Node.js 代理，约 80 行，零依赖 |
| 启动脚本 | `C:\Users\Administrator\image-strip-proxy\start.bat` | 双击启动代理 |
| 计划任务 | `ImageStripProxy` | Windows 开机自启动，崩溃 1 分钟后自动重启 |

## 配置变更

`~/.claude/settings.json` 中两处 URL 改为指向本地代理：

```json
{
  "env": {
    "ANTHROPIC_BASE_URL": "http://localhost:8080"
  },
  "base_url": "http://localhost:8080"
}
```

代理内部硬编码转发目标为讯飞 API：`https://maas-coding-api.cn-huabei-1.xf-yun.com/anthropic`

## 环境变量（可选）

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `PROXY_PORT` | `8080` | 代理监听端口 |
| `TARGET_BASE_URL` | 讯飞 API 地址 | 转发目标 |

## 代理行为

- 检测请求体中 `messages[*].content[]` 里的 `type: "image"` 和 `type: "image_url"` 块
- 剥离这些块，如果过滤后 content 为空则插入占位文本 `[image removed — use MiniMax MCP for image analysis]`
- 非 JSON 请求原样转发
- 控制台输出剥离日志，便于排查

## 运维命令

```bash
# 检查代理是否运行
curl -s http://localhost:8080/ -X POST -H "Content-Type: application/json" -d '{"test":1}'

# 手动启动
node C:/Users/Administrator/image-strip-proxy/proxy.mjs

# 查看计划任务状态
powershell -Command "Get-ScheduledTask -TaskName ImageStripProxy"

# 手动触发计划任务
powershell -Command "Start-ScheduledTask -TaskName ImageStripProxy"

# 停止计划任务
powershell -Command "Stop-ScheduledTask -TaskName ImageStripProxy"

# 删除计划任务
powershell -Command "Unregister-ScheduledTask -TaskName ImageStripProxy -Confirm:$false"
```

## 方案选型记录

| 方案 | 结论 | 原因 |
|------|------|------|
| Claude Code 配置禁用图片 | 不可行 | 无此配置项，GitHub 有多个 open 的 feature request |
| one-api | 不可行 | 不支持 image_url 剥离或按内容类型路由 |
| new-api | 不可行 | 同上，需 fork 改造 |
| LiteLLM | 可行但过重 | 支持 image URL→base64 转换，但不支持直接剥离；/v1/messages 路径有未合并 bug；需写 call_hook 才能剥离；框架重，兼容性风险高 |
| **自写 Node 代理** | **采用** | 零依赖、30 行核心逻辑、完全可控、直接剥离 |

## 注意事项

- 代理仅剥离发给讯飞的 image 内容，**不影响 MiniMax MCP 的图片识别功能**
- 如需修改转发目标，编辑 `proxy.mjs` 中的 `TARGET` 常量或设置 `TARGET_BASE_URL` 环境变量
- 代理重启后 Claude Code 无需重启，下次请求自动走新连接
