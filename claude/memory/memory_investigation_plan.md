# 多端记忆系统调查报告生成方案

## 一、方案概述

**目标**：生成一份完整的调查报告，用于整合三套系统的记忆（主机 Claude Code + 服务器 Claude Code + 服务器龙虾）

**现状分析**：
- 当前环境：Windows (D:\SimonApp)
- 目标环境：Linux (/home/simon/SimonApp) + 龙虾系统
- 需要收集：配置、记忆存储、MCP 配置、项目信息、错误修复历史

## 二、调查报告内容模板

### 标准报告结构

```markdown
# 多端记忆系统调查报告

## 1. Claude Code 版本信息
```
### 主机 Claude Code
```
claude --version 输出：
[版本号]

### 服务器 Claude Code
```
claude --version 输出：
[版本号]

### 龙虾版本
```
[OpenClaw/有道龙虾/其他] --version 输出：
[版本号]

## 2. 全局配置文件

### 主机 ~/.claude/CLAUDE.md
```
路径：[存在/不存在]
内容预览（前30行）：
[内容]

### 服务器 ~/.claude/CLAUDE.md
```
路径：[存在/不存在]
内容预览（前30行）：
[内容]

### 龙虾全局配置
```
路径：[例如 ~/.openclaw/config.yml]
存在状态：[存在/不存在]
关键配置：
[配置内容]

## 3. 项目级配置文件

### 主机项目 CLAUDE.md
```
项目路径：[当前工作目录]
存在状态：[存在/不存在]
内容预览（前30行）：
[内容]

### 服务器项目 CLAUDE.md
```
项目路径：[/home/simon/SimonApp 或其他]
存在状态：[存在/不存在]
内容预览（前30行）：
[内容]

## 4. 自动记忆存储情况

### 主机 ~/.claude/projects/ 目录结构
```
[ls -la ~/.claude/projects/ 输出]

当前项目记忆目录：
[MEMORY.md 及相关文件列表]

### 服务器 ~/.claude/projects/ 目录结构
```
[ls -la ~/.claude/projects/ 输出]

当前项目记忆目录：
[MEMORY.md 及相关文件列表]

### 龙虾记忆存储
```
记忆目录：[例如 ~/.openclaw/memory/]
存储方式：[文件系统/数据库/其他]
关键记忆文件：
[文件列表]

## 5. MCP 服务器配置

### 主机 MCP 配置
```
项目级 .mcp.json：
[存在/不存在]
[如果存在，显示内容]

全局 ~/.claude.json 中 mcpServers 字段：
[如果存在，显示内容]

### 服务器 MCP 配置
```
项目级 .mcp.json：
[存在/不存在]
[如果存在，显示内容]

全局 ~/.claude.json 中 mcpServers 字段：
[如果存在，显示内容]

### 龙虾 MCP 配置
```
配置文件：[例如 ~/.openclaw/mcp.json]
已配置的 MCP 服务器：
[服务器列表]

## 6. 当前项目基本信息

### 主机项目（D:\SimonApp）
```
技术栈：
[例如 Node.js/Python/其他]

核心目录结构（3-5个）：
- [目录1]：[说明]
- [目录2]：[说明]
- [目录3]：[说明]

主要依赖：
[package.json 或 requirements.txt 关键依赖]

### 服务器项目（/home/simon/SimonApp）
```
技术栈：
[例如 Node.js/Python/其他]

核心目录结构（3-5个）：
- [目录1]：[说明]
- [目录2]：[说明]
- [目录3]：[说明]

主要依赖：
[package.json 或 requirements.txt 关键依赖]

### 龙虾项目
```
主要技能：
[技能列表]

工作目录：
[路径]

关键配置：
[配置内容]

## 7. 最近3次错误修复案例

基于会话记忆或项目 memory/ 目录中的记录：

### 案例1：[错误名称]
```
错误现象：
[具体描述]

修复方法：
[具体步骤]

相关记忆文件：
[如果有，列出文件路径]

### 案例2：[错误名称]
```
错误现象：
[具体描述]

修复方法：
[具体步骤]

相关记忆文件：
[如果有，列出文件路径]

### 案例3：[错误名称]
```
错误现象：
[具体描述]

修复方法：
[具体步骤]

相关记忆文件：
[如果有，列出文件路径]

## 8. 网络与访问配置

### 主机到服务器访问
```
SSH 配置：
[~/.ssh/config 相关内容]

访问方式：
[例如：ssh user@server]

### 服务器环境
```
操作系统：
[例如 Ubuntu 20.04]

网络状态：
[是否能访问外网、内网等]

## 9. 备份与同步现状

### 现有备份方案
```
[是否有 Git 仓库/云存储/其他备份方式]

### 现有同步方案
```
[是否已有某种同步机制]

## 10. 推荐的整合方案（初步）

基于上述信息，初步推荐：
[方案A/方案B/方案C]

理由：
[分析]
```

## 三、执行命令集合

### 🔹 主机 Claude Code 执行的命令

```bash
# 1. 查看版本
claude --version

# 2. 查看全局配置
cat ~/.claude/CLAUDE.md 2>/dev/null || echo "全局 CLAUDE.md 不存在"

# 3. 查看项目级配置
cat ./CLAUDE.md 2>/dev/null || echo "项目级 CLAUDE.md 不存在"

# 4. 查看记忆目录
ls -la ~/.claude/projects/ | head -20

# 5. 查看当前项目记忆
find ~/.claude/projects/ -name "MEMORY.md" -type f 2>/dev/null | head -5

# 6. 查看 MCP 配置
cat .mcp.json 2>/dev/null || echo "项目级 .mcp.json 不存在"
cat ~/.claude.json | grep -A 20 "mcpServers" 2>/dev/null || echo "全局 mcpServers 未配置"

# 7. 查看项目结构
ls -la

# 8. 查看依赖文件
cat package.json 2>/dev/null | head -30 || cat requirements.txt 2>/dev/null | head -30

# 9. 查看 SSH 配置
cat ~/.ssh/config 2>/dev/null || echo "SSH config 不存在"
```

### 🔹 服务器 Claude Code 执行的命令

```bash
# 1. 查看版本
claude --version

# 2. 查看全局配置
cat ~/.claude/CLAUDE.md 2>/dev/null || echo "全局 CLAUDE.md 不存在"

# 3. 查看项目级配置（在 SimonApp 目录下执行）
cat ./CLAUDE.md 2>/dev/null || echo "项目级 CLAUDE.md 不存在"

# 4. 查看记忆目录
ls -la ~/.claude/projects/ | head -20

# 5. 查看当前项目记忆
find ~/.claude/projects/ -name "MEMORY.md" -type f 2>/dev/null | head -5

# 6. 查看 MCP 配置
cat .mcp.json 2>/dev/null || echo "项目级 .mcp.json 不存在"
cat ~/.claude.json | grep -A 20 "mcpServers" 2>/dev/null || echo "全局 mcpServers 未配置"

# 7. 查看项目结构（在 SimonApp 目录下执行）
ls -la

# 8. 查看依赖文件
cat package.json 2>/dev/null | head -30 || cat requirements.txt 2>/dev/null | head -30

# 9. 查看系统信息
uname -a
```

### 🔹 服务器龙虾执行的命令

#### 如果是 OpenClaw

```bash
# 1. 查看版本
openclaw --version

# 2. 查看配置目录
ls -la ~/.openclaw/

# 3. 查看全局配置
cat ~/.openclaw/config.yml 2>/dev/null || cat ~/.openclaw/openclaw.conf 2>/dev/null

# 4. 查看记忆存储
ls -la ~/.openclaw/memory/ 2>/dev/null || echo "记忆目录不存在"

# 5. 查看 MCP 配置
cat ~/.openclaw/mcp.json 2>/dev/null || echo "MCP 配置不存在"

# 6. 查看技能列表
ls -la ~/.openclaw/skills/ 2>/dev/null || echo "技能目录不存在"
```

#### 如果是有道龙虾

```bash
# 1. 查看版本
lobsterai --version

# 2. 查看配置目录
ls -la ~/.lobsterai/

# 3. 查看全局配置
cat ~/.lobsterai/config.yml 2>/dev/null || cat ~/.lobsterai/lobsterai.conf 2>/dev/null

# 4. 查看记忆存储
ls -la ~/.lobsterai/memory/ 2>/dev/null || echo "记忆目录不存在"
```

## 四、Claude Code 执行 Prompt

### 🔹 主机 Claude Code Prompt

复制以下内容发送给主机上的 Claude Code：

```
请帮我生成一份"多端记忆系统调查报告"，按以下结构输出，每项请基于当前环境实际检查结果填写，不要编造：

# 多端记忆系统调查报告（主机）

## 1. Claude Code 版本
运行 claude --version 的输出。

## 2. 全局 CLAUDE.md 内容
读取 ~/.claude/CLAUDE.md 的前 30 行（如果不存在请说明）。

## 3. 项目级 CLAUDE.md 内容
在当前项目根目录下读取 ./CLAUDE.md 的前 30 行。

## 4. 自动记忆（MEMORY.md）存储情况
列出 ~/.claude/projects/ 下的目录结构（第一层）。

## 5. MCP 服务器配置情况
读取项目根目录 .mcp.json 的内容（如果存在），以及 ~/.claude.json 中 mcpServers 字段的内容。

## 6. 当前项目基本信息
技术栈、主要目录结构（3～5 个核心目录）、主要依赖。

## 7. 你最近 3 次遇到并修复过的错误
根据会话记忆总结，包括错误现象和修复方法。

## 8. 网络与访问配置
查看 ~/.ssh/config 内容，了解如何访问服务器。

请完整执行上述所有检查，并生成完整的调查报告。
```

### 🔹 服务器 Claude Code Prompt

复制以下内容发送给服务器上的 Claude Code：

```
请帮我生成一份"多端记忆系统调查报告"，按以下结构输出，每项请基于当前环境实际检查结果填写，不要编造：

# 多端记忆系统调查报告（服务器）

## 1. Claude Code 版本
运行 claude --version 的输出。

## 2. 全局 CLAUDE.md 内容
读取 ~/.claude/CLAUDE.md 的前 30 行（如果不存在请说明）。

## 3. 项目级 CLAUDE.md 内容
在 /home/simon/SimonApp 目录下读取 ./CLAUDE.md 的前 30 行。

## 4. 自动记忆（MEMORY.md）存储情况
列出 ~/.claude/projects/ 下的目录结构（第一层）。

## 5. MCP 服务器配置情况
读取 /home/simon/SimonApp/.mcp.json 的内容（如果存在），以及 ~/.claude.json 中 mcpServers 字段的内容。

## 6. 当前项目基本信息
技术栈、主要目录结构（3～5 个核心目录）、主要依赖。

## 7. 你最近 3 次遇到并修复过的错误
根据会话记忆或 memory/ 目录中的文件总结，包括错误现象和修复方法。

## 8. 系统信息
运行 uname -a 获取系统信息。

请完整执行上述所有检查，并生成完整的调查报告。
```

### 🔹 服务器龙虾 Prompt

复制以下内容发送给服务器上的龙虾：

```
请帮我生成一份"龙虾记忆系统调查报告"，按以下结构输出，每项请基于当前环境实际检查结果填写，不要编造：

# 龙虾记忆系统调查报告

## 1. 龙虾版本
运行版本查询命令的输出。

## 2. 全局配置
读取配置文件的内容（例如 ~/.openclaw/config.yml）。

## 3. 记忆存储
列出记忆目录的内容和存储方式。

## 4. MCP 配置
查看 MCP 相关配置（如果存在）。

## 5. 技能列表
列出已安装的技能。

## 6. 最近 3 次错误修复
根据记忆或日志总结最近遇到的错误和修复方法。

请完整执行上述所有检查，并生成完整的调查报告。
```

## 五、整合方案选择建议

根据调查报告结果，选择以下方案之一：

### 方案A：Git 同步（Claude Code 之间）
适用条件：
- 只需要同步 Claude Code 的记忆
- 龙虾有独立的记忆系统
- 用户熟悉 Git

工具：claudefy

### 方案B：MCP 统一记忆服务器
适用条件：
- 需要三套系统共享记忆
- 可以接受部署额外服务
- 龙虾支持 MCP 协议

工具：Mem0、mcp-memory-service

### 方案C：ContextMate
适用条件：
- 龙虾是 OpenClaw 原生版
- 不想折腾配置
- 接受使用第三方云服务

工具：ContextMate

## 六、执行顺序

1. **立即执行**：让三个系统分别生成调查报告
2. **收集汇总**：将三份报告汇总分析
3. **方案选择**：根据实际环境选择最适合的方案
4. **实施部署**：按照选定方案的步骤执行
5. **测试验证**：测试记忆在三套系统间的同步效果

## 七、注意事项

1. **安全性**：记忆内容可能包含敏感信息，确保同步方案的安全性
2. **性能**：大规模记忆同步可能影响性能，考虑增量同步
3. **兼容性**：确保三套系统对记忆格式的兼容性
4. **备份**：实施前务必备份现有记忆数据
5. **回滚**：准备回滚方案，以防整合失败

## 八、预期成果

完成整合后，预期达到以下效果：

1. 任一系统修复的错误，其他系统能够调用相关知识
2. 三套系统的记忆保持同步更新
3. 减少重复劳动，避免重复踩坑
4. 提高整体开发和维护效率
