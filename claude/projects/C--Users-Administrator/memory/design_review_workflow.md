---
name: Design Review Workflow
description: 设计完成后找DeepSeek论证，不找用户确认；论证通过直接写文档进实现
type: feedback
originSessionId: e410e130-ebb7-4681-9920-cda201f037ac
---
设计/方案完成后，找 DeepSeek 论证可行性，不找用户确认。论证通过直接写设计文档、进实现计划。

**Why:** 用户明确要求不要让他来确认设计，而是用 DeepSeek 做技术论证。

**How to apply:** 展示设计后，调用 DeepSeek（通过 ask_doubao 或其他可用方式）进行技术评审，记录论证结果，通过则直接推进，不通过则修改后再论证。