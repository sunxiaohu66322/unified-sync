---
name: agent-type-routing
version: 1.0
description: Agent类型路由策略 — 借鉴Claude Code 5种Agent类型，为Hermes delegate_task选择最优子代理类型
trigger: 当使用delegate_task时，必须参考此skill选择合适的Agent类型
---

# Agent类型路由策略

## 背景
Claude Code定义了5种Agent类型（Sankalp逆向发现），每种有不同的上下文继承和工具权限。Hermes的delegate_task可以借鉴此分类，提升子代理效率。

## 5种Agent类型

| 类型 | 上下文 | 工具权限 | 适用场景 | Hermes映射 |
|------|--------|---------|---------|-----------|
| **general-purpose** | 继承全部 | 全工具 | 复杂多步骤任务 | `role: "leaf"` + 全toolsets |
| **Explore** | Fresh slate | 只读(Read/Grep/Glob) | 代码库搜索、信息收集 | `role: "leaf"` + `toolsets: ["web", "terminal"]` 禁止写操作 |
| **Plan** | 继承全部 | 全工具(只读倾向) | 架构规划、方案设计 | `role: "orchestrator"` + 全toolsets |
| **guide** | 无 | 文档查询 | 查询文档/API | `role: "leaf"` + `toolsets: ["web"]` |
| **statusline** | 无 | UI操作 | 状态显示 | 不适用(Hermes无UI) |

## 使用规则

### 1. 信息收集任务 → Explore
```
delegate_task(
  goal="搜索抖店违规修复的所有相关代码",
  toolsets=["terminal", "file"],  # 只读工具
  role="leaf"
)
```
- Explore代理不修改任何文件
- 返回summary（有损压缩），主代理需要时自己读文件
- 适合：代码搜索、文档查找、数据收集

### 2. 架构规划任务 → Plan
```
delegate_task(
  goal="设计批量修复违规的架构方案",
  toolsets=["terminal", "file", "web"],
  role="orchestrator"  # 可以继续派生子代理
)
```
- Plan代理可以派生Explore子代理
- 输出是方案文档，不是代码
- 适合：系统设计、方案论证、任务拆分

### 3. 执行任务 → general-purpose
```
delegate_task(
  goal="实现违规修复脚本",
  toolsets=["terminal", "file", "web"],
  role="leaf"
)
```
- 全工具权限
- 适合：写代码、改配置、执行操作

### 4. 抖店场景映射

| 抖店任务 | Agent类型 | 说明 |
|---------|----------|------|
| 搜索12个店铺的违规商品 | Explore | 并行搜索，不修改 |
| 设计批量修复方案 | Plan | 先论证再执行 |
| 执行批量修复 | general-purpose | 实际修改数据 |
| 查询抖店API文档 | guide | 只查文档 |
| 比价拼多多商品 | Explore | 只读搜索 |

## 关键原则

1. **最小权限**：Explore代理不应有写权限，防止意外修改
2. **上下文隔离**：Explore用fresh slate避免主context污染
3. **并行优先**：多个Explore任务应并行执行（Sankalp建议3个子代理并行搜索）
4. **Scratchpad模式**：子代理用临时文件记录中间结果，避免主context膨胀
