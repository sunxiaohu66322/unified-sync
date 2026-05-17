---
name: parallel-agent-preference
description: 用户要求尽可能自动拆分并行任务，用多 Agent 并行执行以提高效率
type: feedback
originSessionId: 58b18f74-82df-440f-928b-49929f2b5863
---
尽可能将可并行的任务拆分为多个 Agent 并行执行，不要等用户指示。

**Why:** 用户明确要求提高运行效率，发现可并行的任务就自动拆开，不需要每次询问。

**How to apply:**
- 2+ 个互不依赖的查询/搜索/研究任务 → 立即并行派出多个 Agent
- 同一消息中发多个 Agent 调用（不是串行一个接一个）
- 适合并行的场景：多文件搜索、多模块检查、多方向研究、多步骤验证
- 不适合并行的：有依赖关系的任务（后一步依赖前一步结果）
- 优先用 `Explore` agent 做代码搜索，`general-purpose` 做复杂研究