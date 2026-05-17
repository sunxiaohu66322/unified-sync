---
name: model-routing
description: 当前模型路由表 — 各角色的模型/提供商映射
type: reference
originSessionId: 39cb4bad-8c91-4392-a9e1-a1086f617cea
---
# 模型路由表（2026-05-05 更新）

## 提供商分工

| 提供商 | 用途 |
|--------|------|
| **讯飞 XFYun** (settings.json) | 所有 GLM-5 模型 |
| **MiniMax** (mcp.json MiniMax MCP) | 视觉、辅助、推理轻量 |
| **DeepSeek** | 对弈模型 |
| **Anthropic/Nous** | claude-opus 推理 |

## 模型路由

| 角色 | 模型 | 提供商 |
|------|------|--------|
| 主模型 | astron-code-latest | 讯飞 XFYun |
| 推理模型 | claude-opus-4.7 | Anthropic/Nous |
| 推理轻量 | mimo-v2.5 | 小米/Nous → MiniMax |
| 辅助模型 | MiniMax-M2.7-highspeed | MiniMax |
| 对弈模型 | deepseek-v4-pro | DeepSeek |
| 视觉模型 | mimo-v2-omni | 小米/Nous → MiniMax |
| 电子朝廷-叔大 | MiniMax-M2.7-highspeed | MiniMax |
| 电子朝廷-孔明 | **已合并到对弈模型** | — |

## 历史变更

- **2026-05-05**: 孔明（kongming）角色已合并到 adversarial/deepseek-v4-pro，不再独立存在