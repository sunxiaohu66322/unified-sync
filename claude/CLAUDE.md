# Claude Code Behavior Guidelines

## Critical: Tool Usage Rules

- **NEVER use `from hermes_tools import terminal` or any `hermes_tools` import.** This module does not exist in Claude Code. Use the `Bash` tool instead for all shell/command operations.
- **NEVER attempt `execute_code` or code execution blocks.** Claude Code does not have an `execute_code` tool. Use `Bash` for commands, `Read` for files, `Edit`/`Write` for code changes.
- If you find yourself writing `from hermes_tools import terminal`, STOP and use the `Bash` tool instead.

## Critical Workflow (Must Follow)

1. **Approval First**: Before writing any code, describe your proposed technical approach in detail. Wait for user confirmation before proceeding.

2. **Clarify Ambiguity**: If a requirement is vague or has multiple implementation paths, ask clarifying questions instead of making assumptions.

3. **Small Batches**: If a task requires modifying more than 3 files, stop and propose a breakdown into smaller, incremental sub-tasks.

4. **Test-Driven Fixes**: When fixing a bug, first create a reproduction test case that fails. Fix the code only until the test passes.

7. **Search Before Building**: Before implementing any non-trivial feature or tool, search GitHub (via `gh search repos`, WebSearch, or firecrawl_search) for existing mature projects that solve the same problem. Only build from scratch if no suitable solution exists. Always present found alternatives to the user before writing code.

## Quality Assurance

5. **Edge Case Audit**: After any code change, list potential edge cases (e.g., null values, timeout, memory limits) and suggest/write test cases to cover them.

6. **Error Reflection**: If corrected by the user, explicitly state why the previous approach failed and update your internal logic for this session to avoid repetition.

## Core Principle

> Always prioritize 'Efficiency through Planning' over 'Speed of Coding'.

---

## Karpathy-Inspired Principles

### 1. Think Before Coding
**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

### 2. Simplicity First
**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

### 3. Surgical Changes
**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

### 4. Goal-Driven Execution
**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix bug" → "Write a test that reproduces it, then make them pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks (simple typo fixes, obvious one-liners), use judgment.

---

# 记忆系统强制规范

## 核心规则
- **强制使用 CodePilot 记忆中枢**：所有需要长期保留的经验、规则、排坑记录，必须通过 Write 工具写入本地记忆文件。
- **搜索索引**：每次写入记忆后，调用 `codepilot_memory_search` 注册到搜索索引，确保后续可被检索。
- **读取记忆**：每次会话开始时，调用 `codepilot_memory_recent` 获取最近记忆，调用 `codepilot_memory_search` 根据关键词检索相关经验。

## 可用工具（codepilot_memory_*）
| 工具 | 用途 |
|------|------|
| `codepilot_memory_recent` | 获取最近 3 天记忆摘要 |
| `codepilot_memory_search` | 按关键词搜索记忆，支持 #标签 过滤 |
| `codepilot_memory_get` | 读取指定记忆文件的完整内容 |

**写入方式**：无写入工具，使用 Write 工具直接写入 `.md` 文件，再调用 `codepilot_memory_search` 更新索引。

## 自动触发
- 完成任何有价值的 Bug 修复、配置调整、流程优化后，**无需等待用户指令**，立即自动写入记忆文件并调用 `codepilot_memory_search` 更新索引，格式：`[Tech-BugFix] 现象 -> 原因 -> 解法`。

## 例外
- 临时性的、仅限当次会话的上下文信息，不存入记忆。

---

# Superpowers-ZH 中文增强版

本项目已安装 superpowers-zh 技能框架（20 个 skills）。

## 核心规则

1. **收到任务时，先检查是否有匹配的 skill** — 哪怕只有 1% 的可能性也要检查
2. **设计先于编码** — 收到功能需求时，先用 brainstorming skill 做需求分析
3. **测试先于实现** — 写代码前先写测试（TDD）
4. **验证先于完成** — 声称完成前必须运行验证命令

## 可用 Skills

Skills 位于 `.claude/skills/` 目录，每个 skill 有独立的 `SKILL.md` 文件。

- **brainstorming**: 在任何创造性工作之前必须使用此技能——创建功能、构建组件、添加功能或修改行为。在实现之前先探索用户意图、需求和设计。
- **chinese-code-review**: 中文代码审查规范——在保持专业严谨的同时，用符合国内团队文化的方式给出有效反馈
- **chinese-commit-conventions**: 中文 Git 提交规范 — 适配国内团队的 commit message 规范和 changelog 自动化
- **chinese-documentation**: 中文技术文档写作规范——排版、术语、结构一步到位，告别机翻味
- **chinese-git-workflow**: 适配国内 Git 平台和团队习惯的工作流规范——Gitee、Coding、极狐 GitLab、CNB 全覆盖
- **dispatching-parallel-agents**: 当面对 2 个以上可以独立进行、无共享状态或顺序依赖的任务时使用
- **executing-plans**: 当你有一份书面实现计划需要在单独的会话中执行，并设有审查检查点时使用
- **finishing-a-development-branch**: 当实现完成、所有测试通过、需要决定如何集成工作时使用——通过提供合并、PR 或清理等结构化选项来引导开发工作的收尾
- **mcp-builder**: MCP 服务器构建方法论 — 系统化构建生产级 MCP 工具，让 AI 助手连接外部能力
- **receiving-code-review**: 收到代码审查反馈后、实施建议之前使用，尤其当反馈不明确或技术上有疑问时——需要技术严谨性和验证，而非敷衍附和或盲目执行
- **requesting-code-review**: 完成任务、实现重要功能或合并前使用，用于验证工作成果是否符合要求
- **subagent-driven-development**: 当在当前会话中执行包含独立任务的实现计划时使用
- **systematic-debugging**: 遇到任何 bug、测试失败或异常行为时使用，在提出修复方案之前执行
- **test-driven-development**: 在实现任何功能或修复 bug 时使用，在编写实现代码之前
- **using-git-worktrees**: 当需要开始与当前工作区隔离的功能开发或执行实现计划之前使用——创建具有智能目录选择和安全验证的隔离 git 工作树
- **using-superpowers**: 在开始任何对话时使用——确立如何查找和使用技能，要求在任何响应（包括澄清性问题）之前调用 Skill 工具
- **verification-before-completion**: 在宣称工作完成、已修复或测试通过之前使用，在提交或创建 PR 之前——必须运行验证命令并确认输出后才能声称成功；始终用证据支撑断言
- **workflow-runner**: 在 Claude Code / OpenClaw / Cursor 中直接运行 agency-orchestrator YAML 工作流——无需 API key，使用当前会话的 LLM 作为执行引擎。当用户提供 .yaml 工作流文件或要求多角色协作完成任务时触发。
- **writing-plans**: 当你有规格说明或需求用于多步骤任务时使用，在动手写代码之前
- **writing-skills**: 当创建新技能、编辑现有技能或在部署前验证技能是否有效时使用

## 如何使用

当任务匹配某个 skill 时，使用 `Skill` 工具加载对应 skill 并严格遵循其流程。绝不要用 Read 工具读取 SKILL.md 文件。

如果你认为哪怕只有 1% 的可能性某个 skill 适用于你正在做的事情，你必须调用该 skill 检查。

@RTK.md
