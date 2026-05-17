---
name: context-rot-guard
version: 1.0
description: Context Rot管理 — 长session中旧信息腐烂的检测与刷新策略
trigger: 当session超过20轮对话，或发现AI重复犯错/遗忘早期信息时
---

# Context Rot管理

## 问题
长session中，AI模型的注意力会逐渐集中在最近的对话上，早期的重要信息被"遗忘"或"腐烂"。
这导致：重复犯错、遗忘约束、偏离目标。

## 来源
Sankalp的Claude Code深度使用经验 + Thomas Landgraf的Context Engineering

## 检测信号
1. AI重复问已回答过的问题
2. AI违反早期设定的约束
3. AI偏离原始目标
4. AI的输出质量明显下降

## 刷新策略

### 策略1：关键信息重申（每10轮）
在长session中，每10轮主动重申：
- 当前任务目标
- 关键约束
- 已做的决策和原因

### 策略2：Compaction后知识重载
context_compressor压缩后，主动重新加载：
- CLAUDE.md中的核心规则
- 当前任务相关的skill
- 关键配置文件

### 策略3：Handoff续接
超过30轮的session，考虑使用handoff机制：
1. 保存当前状态到 ~/.hermes/handoffs/
2. 新session读取handoff文件续接
3. 新session从干净上下文开始，避免rot

### 策略4：分层上下文
- 活跃上下文：当前正在处理的信息（最近5轮）
- 参考上下文：可能需要查阅的信息（5-20轮）
- 长期上下文：CLAUDE.md/MEMORY中的持久信息

## 实施方式
- 不改核心代码
- 通过CLAUDE.md指引和skill提醒
- handoff-command.sh已部署在~/.hermes/handoffs/