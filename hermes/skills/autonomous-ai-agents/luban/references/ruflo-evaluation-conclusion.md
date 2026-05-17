# Ruflo 项目研究结论 2026-05-13

## 项目概况
- GitHub: https://github.com/ruvnet/ruflo
- Stars: 47,884 ⭐ | Forks: 5,300 | License: MIT
- 技术栈: TypeScript, Node.js 20+, pnpm monorepo
- 定位: Claude Code的多Agent编排平台（前身Claude Flow）

## 核心架构

### 两条安装路径
- Path A: Claude Code Plugin — 零文件侵入，只加slash commands
- Path B: `npx ruvflo init` — 完整安装，98 agents + 60 commands + 30 skills + MCP server + hooks + daemon

### 插件体系（32个原生插件）
- 核心: ruflo-core/swarm/autopilot/loop-workers/workflows/federation
- 记忆: ruflo-agentdb(HNSW索引)/rag-memory/rvf/ruvector/knowledge-graph
- 智能: ruflo-intelligence(SONA学习)/daa/ruvllm/goals(GOAP A*规划)
- 代码质量: ruflo-testgen/browser(Playwright)/jujutsu/docs
- 安全: ruflo-security-audit/aidefence
- DevOps: ruflo-observability/cost-tracker

### WorkflowEngine核心能力
- 任务依赖解析（拓扑排序）
- 并行执行（executeParallel）
- 暂停/恢复（pauseWorkflow/resumeWorkflow）
- 从持久化状态恢复（restoreWorkflow）
- 回滚机制（rollbackOnFailure，逆序执行onRollback）
- 事件驱动（EventBus: workflow:started/completed/failed/taskComplete）
- 分布式执行（executeDistributedWorkflow，多SwarmCoordinator）

### Task状态机
```
pending → in-progress → completed | failed | paused | cancelled
```

## 对鲁班三个待办问题的评估

### 待办1: Telegram interrupt机制改造
**结论: ❌ 无用**
- ruflo没有Telegram适配层，通信走MCP stdio/HTTP/WebSocket
- interrupt是Hermes gateway的Python代码问题（`gateway/run.py:1958`的`running_agent.interrupt()`）
- ruflo的TypeScript代码完全不涉及Hermes进程管理

### 待办2: 鲁班SDK路由重新诊断
**结论: ❌ 无用**
- ruflo有自己的任务路由（SwarmCoordinator），但那是TypeScript的agent编排路由
- 鲁班的SDK路由问题是Python代码bug：守卫C3模板指向`hermes_integration.write_code()`（老路径/subprocess），应指向`luban_daemon.route_task_sync()`（SDK L1快速路径）
- 这是1处Python代码修改，不需要TypeScript编排系统

### 待办3: 中断后自动恢复
**结论: ⚠️ 概念可参考，但实际价值低**
- ruflo的WorkflowEngine有pause/resume/restoreWorkflow
- 但这是TypeScript内存状态管理，进程被杀后内存全丢
- 鲁班已有类似机制：`/tmp/luban_tasks.json`任务恢复队列 + `activity.jsonl`事件日志
- 真正卡住的是Telegram interrupt强杀进程——需要改interrupt模式，pause/resume才有意义

## 总体结论: 不适用

### 反对理由（核心）
1. **架构冲突** — ruflo让Claude Code当主角（编排Claude Code的swarm），鲁班让Hermes当主角（Hermes调Claude Code执行代码）。控制方向相反。
2. **语言栈不兼容** — ruflo是TypeScript/Node.js，鲁班是Python。集成需Python调Node.js，多一层进程开销。
3. **营销型项目** — 47.9k⭐但源码骨架空。`v3/src/task-execution/domain/`只有一个Task.ts，很多plugin目录返回404。概念展示型，非生产系统。

### 支持理由（少数）
1. WorkflowEngine的pause/resume概念设计可参考（但鲁班已有）
2. 事件驱动架构可参考（但鲁班已有luban_logger.py）
3. GOAP A*规划器概念有趣（但鲁班不需要AI规划器，任务路由是确定性的三级降级）

## 与AionUi评估的对比

| 维度 | AionUi (24.9k⭐) | Ruflo (47.9k⭐) |
|------|------------------|-----------------|
| 技术栈 | Electron+React+Bun | TypeScript+Node.js |
| 定位 | AI Agent桌面GUI客户端 | Claude Code编排平台 |
| 对鲁班有用? | ❌ | ❌ |
| 共同问题 | 架构冲突+协议重复 | 架构冲突+语言不兼容 |
| 唯一价值 | Windows可视化监控 | pause/resume概念参考 |

## 教训: 评估开源项目的判断标准

对鲁班系统有用的外部项目必须同时满足：
1. **Python原生** — 鲁班和Hermes都是Python，TypeScript项目需要额外进程桥接
2. **Hermes主控方向** — 不能要求Claude Code当主角
3. **解决具体bug** — 鲁班的问题是Python代码bug（路由指向、interrupt机制），不是缺少编排框架
4. **生产可用** — 概念展示型项目（骨架空、plugin目录404）不应投入时间评估

## 实际建议（不需要ruflo）

1. **优先改interrupt模式**: config.yaml `busy_input_mode: "interrupt"` → `"queue"`
2. **修复C3模板路由**: `hermes_integration.write_code()` → `luban_daemon.route_task_sync()`
3. **自动恢复**: 新消息到达时先检查`/tmp/luban_tasks.json`有无未完成任务
