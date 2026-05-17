---
name: "deepseek-course-correct"
description: "长任务执行跑偏检测与战略纠偏诊断——当Hermes陷入局部死循环或目标漂移时，用轻量模型做方向性诊断"
---

# 战略纠偏 — 长任务跑偏检测与监督

## 设计理念

纠偏的核心矛盾是**"自己监督自己"的死锁**：Agent跑偏时恰恰意识不到自己跑偏，被动技能需要Agent主动调用，但跑偏时Agent不会主动调用。

因此纠偏系统必须是**外部驱动的**——不依赖Agent主动触发，而是由独立机制自动检测并干预。

| 层级 | 机制 | 角色 | 模型 |
|------|------|------|------|
| 第一层 | Prompt纪律（软约束） | 预防80%低级跑偏 | 无（system prompt） |
| 第二层 | 工具调用拦截（硬约束） | 实时记录+不可逆操作检测 | 无（monkey-patch） |
| 第三层 | 外部心跳监督 | 语义级跑偏检测 | 讯飞（轻量LLM） |
| 第四层 | Git快照回滚 | 安全网 | 无 |

## 触发条件

### 第一层：Prompt纪律（自动生效，无需触发）

写入system prompt/CLAUDE.md的规则，对正常状态Agent有效：

1. **操作前声明**：每次修改文件前，必须声明"此修改与用户需求的直接关系"。说不清楚就不改。
2. **强制工具调用预算**：用户需求→估算所需工具调用次数→设定预算。超预算暂停问用户。
3. **禁止连锁修改**：用户没要求的文件不修改。"顺便改一下"必须先问。

### 第二层：工具调用拦截（自动生效，无需触发）

通过monkey-patch Hermes工具调用入口，实时记录每次工具调用到JSONL文件：
- 记录：时间戳、工具名、参数摘要、是否不可逆操作
- 不可逆操作（rm -rf, git push --force, drop table等）秒级检测+通知主人
- 预算耗尽时通知主人
- **不阻止操作，只通知**——主人做最终决策

### 第三层：外部心跳监督（cronjob自动触发）

cronjob每5分钟运行一次，读取第二层的操作记录：
1. 规则前置过滤（零成本）：同一文件修改≥5次、工具调用超预算2倍、服务重启≥3次
2. 规则触发后调用轻量LLM（讯飞）做语义判断
3. LLM输入：[原始任务意图] + [过去5分钟操作摘要]
4. LLM输出：是否跑偏 + 原因
5. 跑偏时通知主人，不自动干预

### 第四层：Git快照回滚（安全网）

定期git snapshot，跑偏后主人可一键回滚。非git目录用tar增量备份。

## 手动触发

- 用户说"跑偏了"/"纠偏"/"方向不对"/"别在这个上面纠结了"
- 用户说"回到最初的目标"/"重新想想"

## 纠偏流程

### 第一步：收集上下文（客观采集，不让 Agent 自己总结）

**必须包含**：
1. **原始目标**：用户最初的任务描述（从对话开头提取，不经过摘要）
2. **执行时间线**：按时间顺序列出所有工具调用（类型、目标、结果摘要）
3. **修改文件清单**：哪些文件被修改了，每个文件修改了几次
4. **错误记录**：所有报错信息（完整堆栈，不摘要）
5. **当前状态**：任务完成度、当前焦点、待处理问题

**采集原则**：
- 原始目标用原文，不摘要
- 执行时间线用结构化格式（JSON/表格），不让 Agent 用自然语言"总结"
- 错误信息保留完整，不截断
- 文件修改次数精确计数

### 第二步：调用轻量模型诊断

**不调用 DeepSeek**，直接用当前会话的模型（讯飞）做诊断。方式：在 execute_code 中构造 prompt，通过 Hermes 自身的推理能力完成诊断。

**诊断 Prompt**（英文，AI间交流用英文更准确）:

```
You are a strategic course-correction advisor. An AI agent has been executing a long task and may have drifted from its original goal.

Analyze the execution trace below and determine:
1. Has the agent drifted from the original goal? If so, where exactly?
2. Is the agent stuck in a local loop or sunk-cost trap?
3. Are priorities correct? Is the core problem being ignored?
4. What should the agent do next? Give at most 3 specific, actionable steps.

Output format:
- DRIFT: YES/NO (with specific explanation)
- DIAGNOSIS: [root cause of the drift, if any]
- RECOMMENDATION: [1-3 specific actionable steps, each must be directly executable as a tool call or file edit]
- CONFIDENCE: HIGH/MEDIUM/LOW
```

### 第三步：输出诊断报告给用户

```
🔍 纠偏诊断
━━━━━━━━━━━━━━━━━━
是否跑偏：是/否
诊断：[一句话根因]
建议：
  1. [具体操作]
  2. [具体操作]
  3. [具体操作]
置信度：高/中/低
━━━━━━━━━━━━━━━━━━
```

**重要**：诊断报告仅供参考，不自动执行。用户决定是否采纳建议。

### 第四步：用户决定后续动作

用户可能的反应：
- "按建议1执行" → Hermes 按建议调整方向
- "不对，继续当前方向" → 忽略诊断，继续执行
- "停，我来重新说明目标" → 暂停任务，等用户新指令

## 与 deepseek-adversary 的关系

| 技能 | 时机 | 模型 | 角色 | 输出 |
|------|------|------|------|------|
| deepseek-adversary | 事前 | DeepSeek v4-pro (thinking) | 红队攻击 | 方案漏洞清单 |
| deepseek-course-correct | 事中 | 讯飞/当前模型 | 战略顾问 | 方向诊断+建议 |

两者不冲突，不互斥。adversary 审方案，course-correct 审执行。模型分工明确：重活给 DeepSeek，轻活用讯飞。

## 成本控制

- 同一任务最多触发 3 次纠偏诊断
- 连续两次诊断建议相似时，不再触发第三次，直接告知用户"可能需要人工干预"
- 每次诊断消耗极少（用讯飞/当前模型，不额外调用 DeepSeek API）

## 已知局限

1. **第一层Prompt纪律是软约束**：LLM不是编译器，prompt指令无硬性约束力。上下文膨胀时指令权重会下降。
2. **第二层只通知不阻止**：主人不在时损害仍可能发生。可选升级为"阻止模式"。
3. **数据库操作保护不足**：四层防御主要针对文件系统。数据库操作需数据库级别只读账号限制。
4. **monkey-patch有维护成本**：Hermes升级时可能需调整注入点。但因为是外挂文件，不影响源码更新。
5. **误报可能**：高频正常操作（如重构）可能触发规则。LLM语义判断可减少误报但不能完全消除。

## 关键设计教训（2026-05-07 三轮对抗审查结论）

1. **"自己监督自己"是死锁**：被动技能需要Agent主动调用，但跑偏时Agent不会主动调用。必须外部驱动。
2. **外挂型≠不侵入**：主人澄清——外挂型是怕开源项目更新冲掉修改，不是不能侵入进程。可以monkey-patch、注入、hook。
3. **纯规则不够，必须接入LLM**：Zora和aistack都证明了这一点。纯规则无法检测语义级跑偏。
4. **但不需要独立智能体进程**：监督者只需"读+判断+通知"，不需要工具调用能力。cronjob+轻量LLM调用足够。
5. **不可逆操作需要秒级检测**：5分钟窗口内可能发生严重损害。工具调用拦截层实现秒级检测。
6. **LLM语义判断需要意图基准**：没有"原始任务意图"作为对比，语义判断退化为异常检测。

## 参考文档

- `references/course-correct-review-v1-v3.md` — 纠偏监督机制改进方案的三轮DeepSeek对抗审查完整记录（v1→v2→v3→最终版，含漏洞追踪、GitHub方案搜集、主人澄清外挂型定义）
