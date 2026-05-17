---
name: yingdao-knowledge-base
description: 影刀RPA知识库（已废弃）——影刀已放弃，转向Playwright+BrowserClaw+MCP自建方案
version: 0.2
status: deprecated
---

# 影刀RPA知识库管理（已废弃）

## 概述

**影刀已放弃（2026-05-10决策）。** 原因：平台绑定限制重、3号Windows未安装影刀、无录像文件可提取、商业RPA不如自建方案灵活。

**替代方案**：双引擎MCP自动化总线（Playwright+BrowserClaw为主引擎，Ui.Vision为副引擎），详见 `doudian-browser-manager` skill。

## 废弃决策记录

- **日期**: 2026-05-10
- **原因1**: 3号Windows上未安装影刀（搜索了Program Files/AppData/注册表/D盘/G盘，均无）
- **原因2**: G:\\InspirationRecorder目录为空，无录像文件可提取复用
- **原因3**: 影刀是商业RPA，有平台绑定限制，不如Playwright+BrowserClaw开源方案灵活
- **原因4**: Gemini方案论证——Playwright+MCP协议是最先进、最轻量的解法
- **替代方案**: 双引擎MCP自动化总线（详见doudian-browser-manager skill的MCP架构部分）
- **主人确认**: 2026-05-10主人问"影刀知识库"时，明确告知从未爬取过影刀数据，仅有4个Obsidian手写笔记

## 如果主人要求重建影刀知识库

影刀官网 yingdao.com 有完整的帮助文档和API文档，可以用与抖店知识库相同的方式（CDP+Scrapling爬虫+ChromaDB入库）建库。但需注意：
- 影刀是商业产品，文档可能需要登录才能访问
- 影刀有桌面客户端和Web端两个体系，文档分散
- 之前决策放弃的原因仍然成立，除非主人明确要求重新评估

## 历史资料（仅供归档参考）

影刀相关资料极少，仅4个Obsidian手写笔记（14 chunks）：

## 现有资料（极少）

| 文件 | 来源 | 内容 |
|------|------|------|
| 影刀RPA应用迁移完整操作指南 | Obsidian笔记 | 10 chunks |
| 影刀SKU价格格式 | Obsidian笔记 | 1 chunk |
| 影刀需要学习的内容 | Obsidian笔记 | 1 chunk |
| 影刀 账号管理 | Obsidian笔记 | 2 chunks |

另有 `RPA_Development_KB.md`（301 chunks），但内容全是占位符垃圾（"[LLM处理结果] 这是关于...的原始抓取内容"），无实际参考价值。

## 陷阱与教训（知识库建设通用经验）

1. **ChromaDB where_document $contains 对中文不可靠** — 搜索中文内容时优先用metadata字段过滤或向量query，不要依赖$contains做中文关键词匹配。
2. **kb_obsidian的embedding维度不匹配** — query时报"expecting 1024, got 384"错误，说明该集合创建时用了不同embedding函数。建库必须用统一的embedding函数，避免重蹈覆辙。
3. **RPA_Development_KB.md是垃圾数据** — 301 chunks全是占位符文本，不要将其作为知识来源。建库时需清洗此类无效数据。
4. **环境变量http_proxy破坏国内站访问** — 运行爬虫前必须 `unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY all_proxy ALL_PROXY`。
5. **ChromaDB重建必须设 HF_HUB_OFFLINE=1** — 避免HuggingFace Hub网络连接错误。
6. **Obsidian同步状态文件结构** — `obsidian_sync_state.json` 的顶层key是 `"files"`，不是直接dict。搜索影刀文件时要用 `data['files']` 而非 `data`。
7. **ChromaDB metadata where 对中文$contains不支持** — `c.get(where={"title": {"$contains": "影刀"}})` 返回0条，即使title含中文。改用 `where_document` 或直接遍历。

## 参考文档

- 抖店知识库的完整爬取经验和陷阱见 `doudian-knowledge-base` skill
- 浏览器自动化方案见 `doudian-browser-manager` skill 和 `browserclaw-bridge` skill
