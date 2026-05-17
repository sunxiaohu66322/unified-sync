# 跨AI记忆共享：单向精准注入模式

## 核心结论

**不做全量记忆共享，只做单向精准注入。**

---

## 架构原则

### 为什么不做全量共享？

| 问题 | 说明 |
|------|------|
| 记忆边界本应隔离 | Hermes管全局用户偏好+项目上下文；鲁班按workdir项目隔离 |
| 一致性风险 | 鲁班修改了共享记忆，Hermes不知道；两边同一记忆版本不同步 |
| 引入复杂度 | 需要冲突解决策略、版本同步、访问控制 |
| 过度共享副作用 | 两个AI互相干扰，信息噪音增加 |

### 为什么Claude Code自己的Auto Memory已经够用？

Claude Code的记忆系统是OpenClaw梦境系统的复刻，包含：
- **CLAUDE.md**：用户手动编写的持久化指令
- **MEMORY.md**：按项目隔离的自动记忆（4类：user/feedback/project/reference）
- **Auto Dream**：凌晨定时记忆整合（把相对时间换绝对日期、合并矛盾、剔除过时）

鲁班自己的MEMORY.md对它自己的任务已经足够。

---

## 正确模式：单向精准注入

### 使用场景

**鲁班在执行 `~/.hermes/` 项目下的任务时，应该知道Hermes的历史教训和主人偏好。**

例如：
- "鲁班之前在守卫自锁死胡同里绕了5个版本"（error-deep-memory）
- "主人对效率极度敏感，重复性操作必须自动化"（主人偏好）
- "鲁班不能用shell命令绕过写代码的任务"（已知错误模式）

### 实施路径（三步走）

#### Step 1（今天可做）：Hermes → 鲁班CLAUDE.md片段

```
文件路径：~/.hermes/.claude/CLAUDE.md
```

当Hermes检测到以下情况时，写入该文件：
1. 鲁班犯了历史已知错误 → 写入"鲁班禁区.md"类条目
2. 主人偏好变化 → 更新主人关键偏好
3. 项目规范变更 → 更新项目上下文

鲁班启动时（workdir在~/.hermes/下），自动加载该文件。

#### Step 2（1周）：打标签+按需同步

- 给部分记忆打 `agent="luban"` 标签
- 鲁班启动时通过MCP调用Hermes的search_memories
- 鲁班也有MCP client能力，可以query

#### Step 3（长期）：统一跨Agent记忆协议

- 统一的记忆schema
- 双向同步但分优先级
- 冲突解决策略（最后写入 vs 重要性优先）

---

## 成功指标

| 指标 | 当前 | 目标 |
|------|------|------|
| 鲁班知道Hermes历史错误数 | 0 | ≥5条关键教训注入 |
| 主人重复解释同一偏好的次数 | 不可量化 | 降低50% |
| 鲁班在同一死胡同重犯次数 | 不可量化 | 归零 |

---

## 不适合的方案（已验证不可行）

| 方案 | 为什么不 |
|------|----------|
| Zengram / Multi-Agent Memory MCP | 跨机器多agent用，需要Qdrant+Docker+API Key，过度工程化 |
| shared_memory_mcp.py | 同上，主人只有一台机器 |
| 全量SQLite共享 | 一致性风险+复杂度高 |

---

## 参考：Claude Code记忆系统三层架构

```
Layer 1: CLAUDE.md（用户手动写）
  ↓ 每个会话完整加载
Layer 2: Auto Memory（Claude自动写，4类分类）
  ↓ MEMORY.md前200行按需注入
Layer 3: Session Memory（fork子agent提取关键内容）
```

来源：2026-04-01技术分析，jimo.studio深度解析
