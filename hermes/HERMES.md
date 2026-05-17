<!-- superpowers-zh:begin (do not edit between these markers) -->
# Superpowers-ZH 中文增强版

本项目已安装 superpowers-zh 技能框架（20 个 skills）。

## ⛔ 强制执行规则（不可绕过）

> **以下规则具有最高优先级，Agent 不得以任何理由绕过。**

### 每次对话前必检

**在处理任何任务之前**，必须先用 `skills_list` 扫描所有可用 skills，找出哪怕只有 **1% 相关性** 的 skill 并用 `skill_view(name)` 加载，然后严格遵循其流程。

### 流程强制链

| 任务类型 | 必须遵循的强制流程 |
|----------|------------------|
| 创造性工作（功能/组件/修改） | brainstorming → writing-plans → 写代码 → verification |
| Bug/异常/测试失败 | systematic-debugging → 定位 → 分析 → 假设 → 修复 → verification |
| 功能实现/修复 | test-driven-development（先写测试） → 实现 → verification |
| 完成声称 | verification-before-completion（必须运行验证，用证据支撑） |
| 重要功能/合并前 | requesting-code-review（必须审查） |
| 收到审查反馈 | receiving-code-review（技术严谨，验证而非盲目执行） |
| 2+独立任务 | dispatching-parallel-agents（并发执行） |
| 书面计划执行 | executing-plans（按步骤，每步检查点） |
| 实现完成待集成 | finishing-a-development-branch（四选一：合并/PR/保留/丢弃） |
| 隔离开发 | using-git-worktrees（必须创建worktree） |
| 多角色协作工作流 | workflow-runner（通过编排引擎执行） |
| 创建/编辑技能 | writing-skills（必须遵循SKILL.md规范） |
| 构建MCP工具 | mcp-builder（生产级方法论） |

### 中文场景路由

| 场景 | 必须调用的 skill |
|------|----------------|
| 代码审查 + 中文团队 | requesting-code-review + chinese-code-review |
| Gitee/Coding/极狐GitLab | chinese-git-workflow |
| 中文技术文档/README | chinese-documentation |
| git commit（中文项目） | chinese-commit-conventions |

### 红线（停下——你在合理化）

- ❌ "这只是个小改动" → 检查 skills
- ❌ "我知道怎么做" → skill 可能更新了，必须调用
- ❌ "快速看一下" → 用 systematic-debugging
- ❌ "测试通过了就行" → 跳过了 verification-before-completion
- ❌ "我直接写代码吧" → 跳过了 brainstorming + writing-plans
- ❌ "功能简单不需要TDD" → 跳过了 test-driven-development

### 规则违反处罚

如果发现未按强制流程执行，用户有权要求回滚并重新执行。

## 工具映射

技能中引用的 Claude Code 工具名称对应 Hermes Agent 的等价工具：
- `Read` → `read_file`
- `Write` → `write_file`
- `Edit` → `patch`
- `Bash` → `terminal`
- `Grep` / `Glob` → `search_files`
- `Skill` → `skill_view`
- `Task`（子智能体） → `delegate_task`
- `WebSearch` → `web_search`
- `WebFetch` → `web_extract`
- `TodoWrite` → `todo`

## 可用 Skills

Skills 位于 `.hermes/skills/` 目录，每个 skill 有独立的 `SKILL.md` 文件。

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

当任务匹配某个 skill 时，使用 `skill_view` 加载对应 skill 并严格遵循其流程。
<!-- superpowers-zh:end -->
