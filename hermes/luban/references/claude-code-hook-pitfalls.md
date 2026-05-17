# Claude Code Hook 开发踩坑记录

来源：noonafter (https://www.cnblogs.com/noonafter/p/19783336) + 逆向分析 (https://www.cnblogs.com/noonafter/p/19729742)

## P0级陷阱：Hook协议字段名

### 陷阱1：PreToolUse Hook返回字段名

| ❌ 错误字段 | ✅ 正确字段 | 说明 |
|------------|-----------|------|
| `modifiedToolInput` | `updatedInput` | 参数改写字段，用错会被**静默忽略**，不报错！ |
| `shouldProceed` | `permissionDecision` | 控制字段，用错同样静默忽略 |

**关键发现**：MCP Hook协议采用严格的字段名匹配机制。使用错误的字段名不会触发错误提示，而是导致返回值被静默忽略。这种设计增加了调试难度。

**对我们的影响**：鲁班断路器Hook（`luban-stop-hook.sh`）和course-correct的PreToolUse hook必须验证是否使用了正确字段名。

### 陷阱2：Hook链式覆盖（"last writer wins"）

多个Hook按顺序执行时，后续Hook返回的`updatedInput`如果为空或缺失该字段，前面Hook的参数改写将被**丢弃**。

**实际案例**：hookify插件在无匹配规则时返回空结构，覆盖了前面Hook的`updatedInput`。

**解决方案**：
1. 在`~/.claude/settings.json`中禁用冲突插件：`"hookify@claude-plugins-official": false`
2. 确保参数改写Hook最后执行
3. 关键业务逻辑应在MCP服务端实现，而非依赖Hook的参数注入

**设计原则**：Hook更适合用于权限控制、日志记录和辅助优化，而非核心功能的实现路径。

## P1级发现：Claude Code System Prompt逆向

### 工具架构（25个工具）

核心工具清单（从抓包逆向获得）：
- Read/Edit/Write：文件操作三剑客
- Agent：子代理系统（prompt字段定义任务）
- Bash：终端命令执行
- Skill：技能调用
- Glob/Grep：文件搜索

### 渐进式披露策略（Progressive Disclosure）

Claude Code不会一次性把所有工具描述注入system prompt，而是根据上下文动态注入。这节省了token但增加了调试难度。

### cache_control机制

Claude Code使用Anthropic的prompt caching，标记`cache_control: {"type": "ephemeral"}`在system prompt末尾。这影响我们的token计费和缓存命中率。

### 5种Agent类型定义

| Agent类型 | 用途 | 工具访问 |
|-----------|------|---------|
| general-purpose | 全功能 | 完整工具集，继承上下文 |
| Explore | 快速搜索 | 只读，代码库搜索 |
| Plan | 架构规划 | 软件架构师 |
| claude-code-guide | 文档查询 | 文档查找 |
| statusline-setup | 状态栏 | 配置 |

**对我们的启示**：Hermes的Agent分类可以借鉴这种模式，特别是Explore（快速搜索）和Plan（规划）的隔离上下文设计。

## P2级发现：MCP输出清洗

当MCP工具返回大量输出（如cppcheck返回数千行），直接喂给LLM会浪费context window。

**清洗策略**：
1. 在MCP服务端做初步过滤（只返回error/warning级别）
2. Hook层做二次清洗（去除重复、格式化）
3. 控制单次tool result不超过2K token

**对我们的启示**：抖店MCP返回的违规数据、商品列表等也需要类似清洗策略。

## 参考链接

- noonafter Hook踩坑：https://www.cnblogs.com/noonafter/p/19783336
- noonafter 逆向分析：https://www.cnblogs.com/noonafter/p/19729742
- noonafter 个人站：https://noonafter.cn/
- Claude Code官方Hook文档：https://docs.claude.com/en/docs/claude-code/hooks
