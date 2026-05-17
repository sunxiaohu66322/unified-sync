---
name: luban
description: ⛔强制路由⛔ 所有代码文件(.py/.js/.ts/.sh等)的创建和修改必须通过鲁班，禁止直接用terminal/patch/write_file操作代码文件。鲁班外挂系统——Claude Code代码执行专家
version: 5.9
---

> **2026-05-12 更新到 v5.10**：T8守卫绕过漏洞根因修复——`_LUBAN_EXEMPT_PREFIXES`移除`/tmp/`和`/var/tmp/`，因为临时目录中的代码文件依然需要走鲁班流程。6项测试全部通过✅。详见`references/tmp-exemption-bypass-bug.md`。

> **2026-05-12 更新到 v5.9**：T7+T8合并修复状态更新 — execute_code已加入守卫拦截列表+AST检测，invoke_hook自动discovery已修复，守卫拦截率恢复~95%。跨节点插件同步问题已发现（Windows缺course-correct插件），方案在references/plugin-cross-node-sync.md。鲁班简单测试(hello.py)端到端验证通过✅。

> **2026-05-10 更新到 v5.8**：战略评估纠正 — 日常代码开发仍走鲁班(luban_write_code)。过度的是多层嵌套(Hermes→鲁班→鲁班再套子Agent)，不是鲁班本身。正确架构：Hermes→1~2个鲁班分身(并行)→每个直接执行代码。Claude Code子Agent四要素(模糊度/价值/瓶颈/出错代价)是参考，不是替代鲁班。鲁班分身模型必须用讯飞(和Hermes一样)，delegation配置应为model=astron-code-latest, provider=xfyun。

> **2026-05-10 更新到 v5.6**：MCP Client `_build_safe_env()` 过滤根因已查清——所有API密钥环境变量被剥离，导致luban_write_code超时。修复：config.yaml中luban段添加完整env配置段。附：MCP SDK版本不兼容问题（日志中大量pydantic验证错误），暂不影响功能但需后续同步。

> **2026-05-08 更新到 v5.4**：多智能体调度架构规划 — Hermes转型指挥官，鲁班一号(Linux CC)/鲁班二号(Win CC)/Hermes三号(Win Hermes)/DeepSeek(方案论证)组成智能体舰队。核心原则：派发给本地智能体，不要SSH远程执行。P0修复已完成✅。

> **2026-05-07 更新到 v5.2**：P3完成 + API环境变量显式注入（关键修复）— subprocess调用Claude Code时必须显式注入ANTHROPIC_AUTH_TOKEN/BASE_URL/MODEL，不依赖Claude Code读settings.json或父进程环境变量

# 鲁班(Luban) — Claude Code外挂系统 v5.2

> **2026-05-07 更新到 v5.2**：P3完成 + API环境变量显式注入（关键修复）— subprocess调用Claude Code时必须显式注入ANTHROPIC_AUTH_TOKEN/BASE_URL/MODEL，不依赖Claude Code读settings.json或父进程环境变量
>
> **2026-05-07 更新到 v5.1**：P3完成 — 操作日志增强、CC结果完整回传、任务状态轮询、Hermes自我审查、走死胡同检测

鲁班是Hermes的代码执行外挂，将代码任务路由给Claude Code处理。所有代码在`~/.hermes/luban/`，独立于Phoenix，升级互不影响。

## ⚠️ 强制路由规则（MUST FOLLOW）

**所有代码任务必须通过鲁班执行，Hermes不得自己写代码。**

### ⚠️ 战略评估：鲁班分身并行架构（2026-05-10纠正）

**日常代码开发仍走鲁班(luban_write_code)**，这不是过度工程化。

**过度的是多层嵌套**：Hermes→鲁班→鲁班再套子Agent。正确架构：

```
Hermes (讯飞/astron-code-latest)
  ├── 鲁班分身1 (讯飞/astron-code-latest) ── 并行执行
  ├── 鲁班分身2 (讯飞/astron-code-latest) ── 并行执行
  └── 鲁班分身3 (讯飞/astron-code-latest) ── 并行执行(备用)
```

**抛球模型**：Hermes像杂技演员同时抛接1~2个球（鲁班分身），不等第一个落手再抛第二个。2~3个并行是极限。

**Claude Code子Agent四要素**（参考，不是替代鲁班）：
1. **模糊度(Ambiguity)** — 任务不清晰，需要探索
2. **价值(Value)** — 子Agent隔离200K上下文带来的收益 vs 开销(4-7x token)
3. **瓶颈(Bottleneck)** — 串行执行成为瓶颈，并行能加速
4. **出错代价(Error Cost)** — 隔离执行出错不会污染主上下文

**⚠️ 鲁班分身模型必须用讯飞（和Hermes一样）**，不是MiniMax。config.yaml delegation配置：
```yaml
# ✅ 正确
delegation:
  model: astron-code-latest
  provider: xfyun
  max_concurrent_children: 3

# ❌ 错误（鲁班分身不是MiniMax）
delegation:
  model: MiniMax-M2.7-highspeed
  provider: custom:minimax
```

| 任务类型 | 正确做法 | 禁止做法 |
|----------|----------|----------|
| 写代码/实现功能 | `execute_code` 调用 `luban.write_code()` | 直接用terminal写文件 |
| 改代码/修bug | `execute_code` 调用 `luban.write_code()` | 直接用patch/terminal改 |
| 代码审查 | `execute_code` 调用 `luban.review_code()` | 自己读代码分析 |
| 重构/优化 | `execute_code` 调用 `luban.write_code()` | 直接改 |
| 多文件任务 | `execute_code` 调用 `luban_parallel` | 逐文件手动改 |

**例外（可直接用patch，不需要走鲁班）**：
- (a) .yaml/.json/.toml/.ini/.env配置文件中的单键值修改（一次patch调用最多改一个key的值）
- (b) 非代码文本文件(.md/.txt/.csv)的编辑
- (c) systemd .service文件、/etc/nginx/下的配置文件（封闭列表，不含"等"）
- (d) 方案设计阶段的纯文档产出（写prompt文件、审查报告、设计文档等.txt/.md文件）——鲁班只在代码实现阶段介入
- (e) npm/pip全局安装包的dist/build产物中的配置性修改——无git仓库、无项目上下文、`npm update`会覆盖的构建产物。典型场景：改host绑定地址、改端口号、改feature flag。**判断标准**：1)文件在node_modules/site-packages的dist/下 2)修改是配置性质（改常量/字符串值），不是逻辑修改 3)无对应的项目源码workdir可走鲁班。**如果项目源码存在且有workdir，必须走鲁班改源码再重新build，不能只改dist**
- (f) **运行中系统的紧急热修复**——改1-3行代码+立即验证的快速调试循环。**判断标准**：1)修改目标是运行中系统（Hermes自身、gateway、plugin等）的核心文件 2)每次patch只改1-3行 3)需要反复试错验证（5-10次循环） 4)鲁班不了解内部上下文，每次调用需重新解释。**约束**：修复验证通过后，必须通过鲁班做正式代码变更记录（写commit message、更新文档）。**不适用于**：新功能开发（>10行）、重构、多文件修改——这些必须走鲁班
- **其他所有.py/.js/.ts/.sh/.go/.rs等代码文件的任何修改，无论多少行，都必须走鲁班**
- **Dockerfile/Makefile/shell脚本等也必须走鲁班（它们是代码，不是配置）**

### 例外(e)的实际案例（2026-05-09 skill-hub部署）

**场景**：skill-hub CLI（npm全局安装）的`dist/server/index.js`中`host: '127.0.0.1'`需改为`'0.0.0.0'`以允许局域网访问。

**为什么走例外而非鲁班**：
1. 文件路径：`~/.npm-global/lib/node_modules/claude-skill-hub/dist/server/index.js`——在npm全局包的dist/下
2. 无git仓库：npm全局安装目录没有.git，鲁班的diff/review功能无法使用
3. 无项目workdir：源码在`/tmp/skillmanager`（临时clone），不是持久项目
4. 修改性质：配置性（改一个字符串常量），不是逻辑修改
5. 会被覆盖：下次`npm update`或`npm install -g .`会重写此文件，改dist不是长期方案

**正确长期方案**（如果需要持久化）：fork项目→改源码→从fork重新build安装。但紧急部署时改dist是合理的临时方案。

**同类场景预判**：
- 改pip包的`site-packages/xxx/config.py`中的默认值
- 改npm包的`dist/`下的常量/URL/端口
- 改任何包管理器安装的构建产物中的配置

**⚠️ 注意**：例外(e)不适用于项目源码！如果文件在`/mnt/hdd/projects/`或任何有git的项目目录下，必须走鲁班。

### 多阶段项目中的鲁班介入时机

| 阶段 | 是否走鲁班 | 原因 |
|------|-----------|------|
| 需求分析 | ❌ | 纯文本讨论 |
| 方案设计（写prompt/方案文档） | ❌ | .txt/.md不是代码 |
| DeepSeek对抗审查 | ❌ | 调API审查文本 |
| 代码实现（写/改.py/.js/.html等） | ✅ 必须 | 这是鲁班的核心场景 |
| 代码审查 | ✅ 必须 | 审查代码文件 |
| 配置文件修改 | ❌ 例外(a) | 单键值改配置 |
| 测试验证 | 看情况 | 写测试代码→走鲁班；跑命令验证→不走 |

### ⚠️⚠️⚠️ 降级决策树（遇到MCP失败时必须立即执行，不许重试MCP）⚠️⚠️⚠️

**核心原则：MCP失败后最多重试1次，第1次失败立即走降级路径。不要反复重试MCP，不要换参数重试，不要等它恢复。MCP服务一旦报告unreachable/超时/异常，立即走降级。**

**降级路径优先级（按顺序执行）：**

**降级1（推荐）：直接import luban_core**
```python
import sys
sys.path.insert(0, "/home/simon/.hermes")
from luban.core import luban
result = luban.write_code("任务描述", workdir="/项目路径")
```

**降级2：CLI方式**
```python
import subprocess
r = subprocess.run(
    ["python3", "/home/simon/.hermes/luban/luban.py", "write", "任务描述", "-w", "/项目路径"],
    capture_output=True, text=True, timeout=300
)
print(f"CLI exit={r.returncode}, stdout={r.stdout[:200]}")
```

**降级3（紧急且仅限非逻辑修改）：Python heredoc写文件**
- 仅限：配置文件(.yaml/.json)、非逻辑修改、紧急修复
- **禁止**：.py/.js等代码文件的逻辑修改
- **风险**：heredoc中 `%` 字符会被Python解释器误解析（如 `%Y-%m-%d` 导致 `KeyError: 'Y'`）
- **正确写法**：用 `cat > file.py << 'PYEOF' ... PYEOF`（单引号heredoc防止变量展开）

**降级判断口诀**：MCP一倒，立刻降级。不重试，不等待，不换参数。

**触发条件**：
- MCP返回 `unreachable` / 超时 / 异常
- MCP返回 `success=false`（即使有输出）
- terminal被鲁班拦截且MCP不健康

---

遇到鲁班MCP工具失败时，**立即走降级，不要反复重试MCP**：

```
luban MCP工具调用失败
    │
    ├─ MCP返回 "unreachable" / 超时 / 异常
    │   └─→ 立即走"降级方式"（见下方），不重试MCP
    │
    ├─ MCP返回 success=false 但有有效输出
    │   └─→ 检查文件是否已创建（CC可能执行成功但返回码非0）
    │
    └─ terminal被鲁班拦截（.py文件）
        └─→ 如果MCP健康，走MCP
              如果MCP不健康，走降级
```

**降级方式**（MCP不可用时，按优先级）：

**降级1（推荐）：直接import luban_core**
```python
import sys
sys.path.insert(0, "/home/simon/.hermes")
from luban.core import luban
result = luban.write_code("任务描述", workdir="/项目路径")
```

**降级2：CLI方式**
```python
import subprocess
r = subprocess.run(
    ["python3", "/home/simon/.hermes/luban/luban.py", "write", "任务描述", "-w", "/项目路径"],
    capture_output=True, text=True, timeout=300
)
print(f"CLI exit={r.returncode}, stdout={r.stdout[:200]}")
```

**降级3（紧急且仅限非逻辑修改）：Python heredoc写文件**
- 仅限：配置文件(.yaml/.json)、非逻辑修改、紧急修复
- **禁止**：.py/.js等代码文件的逻辑修改
- **风险1（已验证）**：`%` 字符会被Python解释器误解析为格式化字符串（如 `%Y-%m-%d` → `KeyError: 'Y'`，`%Y`被当作替换字段）。修复：用单引号heredoc `<< 'EOF'` 或在%%前加反斜杠`\%`
- **风险2（已验证）**：base64传Python到Windows时，`powershell -Command "..."`中嵌套双引号极易冲突。修复：单引号包围ENCODED变量（防止bash展开），或用临时文件方式
- **风险3（已验证）**：PowerShell的`Set-Content -Encoding UTF8`会加UTF-8 BOM，Python的`json.load()`不识别BOM。修复：用Python脚本读写JSON，或`open(path, "r", encoding="utf-8-sig")`

**最多重试1次MCP**，失败后必须走降级。**任何时候不得自行决定绕过鲁班直接用terminal写代码文件**。

### 执行步骤（每次代码任务必须按此流程）

1. **调用 execute_code 工具**（首选，2026-05-12降级MCP）：
   - `execute_code` 调用 `luban.write_code(task="任务描述", workdir="/项目路径")`
   - 直接import luban_core，不走不稳定MCP

2. **检查结果**：如果 success 为 True，向主人汇报结果

3. **失败处理**：
   - 第1次失败：检查error，如果是"unreachable"或超时，**立即走降级**
   - 降级后成功：汇报结果
   - 降级后仍失败：向主人报告鲁班不可用，请求指示

### 硬拦截：course-correct plugin路由守卫

**2026-05-09 新增**：通过 `plugins/course-correct/__init__.py` 的 `pre_tool_call` hook 实现代码文件操作硬拦截，不再依赖软路由自觉遵守。

**拦截逻辑**（`_is_code_file_operation`函数）：
- 拦截工具：`write_file`、`patch`、`terminal`、**`execute_code`**（2026-05-11新增）
- 拦截扩展名：`.py .js .ts .tsx .jsx .sh .bash .zsh .go .rs .java .kt .c .cpp .h .hpp .rb .php .swift .dart .lua .r .R .sql .pl .pm .m .mm .scala .clj`
- 不拦截（例外）：`.yaml .yml .json .toml .ini .env .cfg .md .txt .csv .tsv .log .service .conf`
- ~~不拦截路径：`/etc/ /proc/ /sys/ /tmp/ /var/tmp/`~~（2026-05-12已移除`/tmp/ /var/tmp/`）
- terminal拦截条件：显式重定向到代码文件（`> file.py`、`tee file.py`、`cat > file.py`）
- execute_code拦截条件：AST分析检测`open(path,'w'/'a')`和`Path().write_text()`写代码文件，AST失败降级正则匹配
- 被阻止时返回 `{"action": "block", "message": "请使用 luban.write_code()"}`

**⚠️ 2026-05-09 关键Bug修复**：`__init__.py`头部缺少`import os`和`import re`，导致`_is_code_file_operation()`每次调用都抛`NameError`，被`invoke_hook()`的try/except静默吞掉→返回None→0次拦截。已修复：添加了`import os`和`import re`。诊断方法见course-correct-system skill的踩坑章节。

**⚠️ 已知绕过路径（DeepSeek三轮审查确认，2026-05-09，2026-05-11修+发现更深层问题）：**

- `execute_code`已在2026-05-11加入`_LUBAN_GUARDED_TOOLS`，使用AST分析检测`open(path,'w'/'a')`和`Path().write_text()`写代码文件，AST失败降级正则 ✅
- `terminal`中的`python -c "open('x.py','w')..."`不会被正则匹配拦截（低频场景）
- **⚠️ 深层根因（2026-05-11发现，已修复）**：`invoke_hook()`在Agent子进程中hooks为空——因为`get_plugin_manager()`是进程内单例，Gateway进程有discovery但Agent子进程没有。**修复**：`plugins.py`模块级`invoke_hook()`函数（1160行）加了`if not manager._hooks: manager.discover_and_load()`自动discovery，3行代码。验证：新进程首次invoke_hook自动discovery→4工具拦截.py全部通过✅
- **⚠️ 路径豁免差异（已修复，2026-05-12）**：之前`/tmp/`在豁免前缀中，导致守卫被绕过。根因：`_LUBAN_EXEMPT_PREFIXES`把临时目录当"安全目录"豁免，但实际上`.py`文件在`/tmp/`下依然是代码文件。**修复**：从豁免列表移除`/tmp/`和`/var/tmp/`。完整根因分析见`references/tmp-exemption-bypass-bug.md`
- 间接执行（pip install恶意包、subprocess嵌套）无法拦截
- 当前代码层面覆盖~95%常见场景，invoke_hook自动discovery修复后运行时拦截率已恢复正常

**验证测试**：12个测试用例全通过，覆盖代码文件拦截/配置文件例外/系统路径例外/terminal命令检测。

**⚠️ 插件跨节点部署（2026-05-11发现）**：Windows Hermes缺`course-correct`和`task-tree-sync`插件是鲁班硬路由失效的根因。插件代码在 `~/.hermes/hermes-agent/plugins/` 但必须同步到 `~/.hermes/plugins/` 运行目录才算部署成功。见 `references/plugin-cross-node-sync.md`。

**旧版luban-guard已于2026-05-09永久移除**（v3.2误报+自锁死+可绕过），替换为course-correct插件的低误报硬拦截。

**Claude Code社区验证**：dev.to文章"Claude Code Ignores Its Own Tools: 3 Hooks That Force It to Behave"证实PreToolUse hook deny+reason是强制模型使用正确工具的成熟模式。GitHub issue #56939提出"redirect hooks"——block后自动调用替代工具返回结果，避免模型把block当error处理（尚未合并）。

### 软路由（作为fallback提示）

当Hermes被拦截后，错误消息会提示"请使用 luban.write_code()"。Hermes应自觉遵循此提示。

**⚠️ 验证铁律：必须端到端，不许测通就算完**

用户明确要求：鲁班系统的验收标准是**真正写出代码文件并验证通过**，不是delegate_task返回成功就收工。

subC2验收标准：
- ✅ 实际创建/修改了代码文件（ls验证）
- ✅ 文件内容符合任务描述（不是空文件或占位内容）
- ❌ delegate_task返回`status: success`不够——必须检查实际产出

subC3多鲁班并行：同理，每个鲁班的任务都必须有实际产出，不能只返回"执行完毕"。

### MCP Server方式（v5.5新增，推荐用于非CLI会话）

**适用场景**：gateway/telegram/api_server等非CLI会话调用鲁班。这些会话无法直接import luban_core，但可以通过MCP工具调用。

**3个MCP工具**：

| 工具 | 功能 | 参数 |
|------|------|------|
| `luban_write_code` | 调用Claude Code执行代码任务 | task(必填), workdir(必填), max_turns(默认10), **timeout**(默认120秒) |
| `luban_read_code` | 读取代码文件内容 | file_path(必填) |
| `luban_health_check` | 健康检查 | 无参数 |

**断路器（2026-05-09 新增）**：
- **per-task timeout**：默认120秒（可覆盖），超时后 SIGTERM→SIGKILL 杀进程组
- **重复输出检测**：连续5行相同输出判定为死循环，自动终止
- **Feature flag**：`LUBAN_CIRCUIT_BREAKER=0` 可禁用重复输出检测（timeout 始终开启）
- **进程组杀灭**：`_kill_process_group()` 函数先 SIGTERM 等待2秒，再 SIGKILL

**调用示例**（Hermes会话中直接调用MCP工具）：
```
# Hermes自动发现luban MCP工具，直接调用
luban_write_code(task="写一个用户认证的FastAPI服务", workdir="/home/simon/projects/myapp")
luban_read_code(file_path="/home/simon/projects/myapp/auth.py")
luban_health_check()
```

**安全机制**：
- workdir必须在`~/.hermes/luban/allowed_workdirs.json`白名单内
- 黑名单：~/.ssh, ~/.aws, ~/.gnupg, /etc, /proc, /sys, /dev, /boot
- luban_read_code额外允许读取`~/.hermes/luban/results/`下的结果文件
- Claude Code CLI的`--disallowedTools`进一步限制敏感路径读写

**配置文件**：
- MCP Server：`~/.hermes/luban/mcp_server.py`（423行）
- 白名单：`~/.hermes/luban/allowed_workdirs.json`
- config.yaml注册：`mcp_servers.luban`段

### CLI方式（备选，适用于terminal调用）
```bash
python3 ~/.hermes/luban/luban.py write "任务描述" -w /项目路径
```

## 触发条件

- 用户要求写代码、改代码、实现功能、代码审查
- Hermes自己需要修改代码文件时（不是配置文件）
- 用户说"鲁班"或"luban"
- 任何涉及 .py/.js/.ts/.sh/.yaml 等代码文件的创建或修改

**诊断方法**：当怀疑鲁班未参与时：
```bash
# 1. 检查鲁班活动日志
python3 ~/.hermes/luban/luban.py --format json log activity -n 20

# 2. 统计会话中各工具调用次数
jq -r '.messages[] | select(.role=="assistant") | .tool_calls[]?.function.name' ~/.hermes/sessions/session_XXXXX.json | sort | uniq -c | sort -rn
```

## ⚠️ 关键陷阱：API环境变量必须显式注入（v5.2修复）

**所有subprocess调用Claude Code的地方，都必须显式注入以下环境变量：**

```python
luban_env = {
    **os.environ,
    "ANTHROPIC_AUTH_TOKEN": LUBAN_CONFIG["xfyun_api_key"],
    "ANTHROPIC_BASE_URL": f"http://localhost:{LUBAN_CONFIG['proxy_port']}",
    "ANTHROPIC_MODEL": LUBAN_CONFIG["xfyun_model"],
    "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
    "API_TIMEOUT_MS": "600000",
}
subprocess.run(cmd, env=luban_env, ...)
```

**为什么不能依赖父进程环境变量或settings.json：**
- `delegate_task`子Agent有独立的terminal session，不继承Hermes主进程的shell环境变量
- Claude Code的`~/.claude/settings.json`中的`env`字段只影响**交互式启动**的Claude Code，不影响subprocess调用
- 讯飞API Key必须通过`x-api-key` header注入（由xunfei-proxy完成），但ANTHROPIC_AUTH_TOKEN必须由调用方提供

**受影响的方法（core.py中）：**
- `LubanCore._run()` — 主执行路径，v5.2已修复
- `LubanCore.resume()` — 续跑路径，v5.2已修复

**讯飞API配置（LUBAN_CONFIG）：**
```python
"xfyun_api_key": "cfe46d1764d812685df99001b70a2d7a:NDhkY2UxMWI2OGIwNTRiNWQyYWVhMTdl",
"xfyun_anthropic_url": "https://maas-coding-api.cn-huabei-1.xf-yun.com/anthropic",
"xfyun_openai_url": "https://maas-coding-api.cn-huabei-1.xf-yun.com/v2",
"xfyun_model": "astron-code-latest",
"proxy_port": 18721,  # xunfei-proxy监听端口
```

## 系统架构

```
~/.hermes/luban/
├── core.py              ← 核心引擎：LubanCore + 安全模块
├── mcp_server.py        ← MCP Server（stdio transport），3个MCP工具，含断路器(timeout+重复输出检测)
├── allowed_workdirs.json ← workdir白名单配置
├── hermes_integration.py ← Hermes Skill适配层 + 心跳追踪
├── luban.py             ← CLI入口（write/scan/review/execute/health/log）
├── luban_parallel.py    ← 并行封装器（多任务+git worktree隔离）
├── luban-command-guard.sh ← Bash命令安全过滤hook
├── work_log.py          ← 工作日志系统（JSONL追加，线程安全）
├── heartbeat.json       ← 心跳状态文件
├── CLAUDE.md            ← 路由规则
├── deepseek_review.py   ← 审查脚本
├── skills/SKILL.md      ← Hermes Skill定义
├── logs/
│   ├── activity.jsonl   ← 每次调用追加一行
│   ├── sessions.json     ← 会话级摘要
│   ├── health.json       ← 健康检查历史
│   └── mcp_server.log   ← MCP Server日志
├── results/             ← 任务结果文件（latest.json + {session_id}.json）
│   └── latest.json       ← Stop/SessionEnd hook写入，供Hermes零轮询读取
├── workspace/           ← 隔离工作区（不是~）
└── tasks/               ← 任务目录

~/.hermes/hooks/
├── model-lock-guard.sh   ← PreToolUse Edit/Write hook
├── luban-command-guard.sh ← Bash hook
└── luban-stop-hook.sh    ← Stop/SessionEnd hook（2026-05-09新增）
```

## CLI用法

```bash
# 代码任务
python3 ~/.hermes/luban/luban.py write "写一个FastAPI服务" -w /path/to/project
python3 ~/.hermes/luban/luban.py scan "找出所有TODO" -w /path
python3 ~/.hermes/luban/luban.py review "审查auth.py" -w /path
python3 ~/.hermes/luban/luban.py execute "改成多线程" -w /path

# 系统状态
python3 ~/.hermes/luban/luban.py health

**返回字段（v5.2）：** `available`/`claude_version`/`api_reachable`(新增)/`api_detail`(新增)/`depth_guard`/`teams_enabled`
python3 ~/.hermes/luban/luban.py --format json log stats
python3 ~/.hermes/luban/luban.py --format json log activity -n 20
python3 ~/.hermes/luban/luban.py --format json log sessions

# Agent Team（实验性）
python3 ~/.hermes/luban/luban.py team "全栈开发" -t '[{"name":"a","role":"后端"}]'
```

## Python调用

```python
# 方式1：从父目录import（推荐，luban作为package）
import sys
sys.path.insert(0, "/home/simon/.hermes")
from luban.core import luban

# 方式2：从luban目录import（core.py已自动添加_LUBAN_DIR到sys.path）
import sys
sys.path.insert(0, "/home/simon/.hermes/luban")
from core import luban

# 写代码 — 注意：workdir必须在~/.hermes/luban/workspace/下（安全限制）
result = luban.write_code("写一个用户服务", workdir="/home/simon/.hermes/luban/workspace")

# 健康检查
health = luban.health_check()
```

**注意**：V5已放开workdir限制，允许任意项目路径。不再需要限制在workspace/下。

## 工作日志系统

鲁班每次被调用都自动记录到`~/.hermes/luban/logs/activity.jsonl`（JSONL追加格式）：

- `log_activation(status, detail)` — 记录激活/不可用/降级状态变化
- `log_activity(task_type, description, ...)` — 记录每次任务执行（含耗时/费用/结果）
- `log_health(available, ...)` — 记录健康检查结果
- `save_session_summary(...)` — 保存会话级摘要

查询接口：
- `get_stats()` — 统计摘要（成功率/按类型统计/总耗时/总费用）
- `get_recent_activity(limit)` — 最近活动记录
- `get_recent_sessions(limit)` — 最近会话摘要
- `get_health_history(limit)` — 健康检查历史

## P3: 监控、审查与死胡同检测（v5.1）

### 任务状态轮询
CC执行后返回`task_id`和`status_file`路径。Hermes可在CC执行期间轮询任务状态：

```python
from hermes_integration import write_code, get_task_status, poll_task

result = write_code("写一个用户服务", workdir="/path/to/project")
task_id = result["task_id"]  # "luban_1778099951889"

# 方式1：单独查询（轮询）
status = get_task_status(task_id)
# status含: status/running|completed|failed, files_created, files_modified, session_id, progress, diff_summary

# 方式2：阻塞等待完成
final_status = poll_task(task_id, interval=5, max_wait=300)
```

状态文件路径：`~/.hermes/luban/tasks/{task_id}.status.json`

### Hermes自我审查（CC完成后自动）
CC执行完毕后，Hermes自动审查结果（不走DeepSeek，轻量）：

```python
from hermes_integration import _hermes_self_review
review = _hermes_self_review(cc_result, hermes_context={"task": "原始任务描述"})
# review含: review_passed(bool), issues(list), warnings(list)
```

审查维度：
1. **功能符合性** — 有无文件生成，输出是否过短
2. **架构一致性** — 文件扩展名是否合理，有无临时文件
3. **安全检查** — diff摘要是否包含敏感词
4. **diff质量** — 变更文件数是否过多（>30个警告）

### DeepSeek深度论证（可选）
```python
from hermes_integration import hermes_review_with_deepseek
ds = hermes_review_with_deepseek(cc_result, hermes_context={"task": "..."})
# ds含: review(str, DeepSeek论证报告), model, error
```

### 走死胡同检测（基于work_log.activity.jsonl）
检测CC是否陷入循环/死胡同（基于`deepseek-course-correct` skill逻辑）：

```python
from hermes_integration import course_correct_check
diagnosis = course_correct_check(recent_limit=50)
# diagnosis含: DRIFT(YES/NO), DIAGNOSIS, RECOMMENDATION, repeat_files, recent_failure_count
```

检测信号：
- 同一文件反复修改≥3次
- 最近5次运行中≥3次失败
- 检测到超时

### 完整P3流程
```python
from hermes_integration import write_code_with_review
result = write_code_with_review(
    task="实现XXX功能",
    workdir="/path/to/project",
    deepseek_review=True,      # 启用DeepSeek深度论证
    hermes_context={"task": "原始任务描述..."}
)
# result = CC结果 + review_report + deepseek_review + course_correct
```

### 操作日志增强（v5.1）
`log_activity`新增字段：
- `session_id` — CC会话ID（可resume）
- `files_created` — CC生成的新文件列表
- `files_modified` — CC修改的文件列表
- `diff_summary` — 代码变更摘要（diff前3个文件）

### diff分析说明
- 非git目录：`diff_summary`为空（正常）
- git目录：显示前3个修改文件的stat（文件名+变更行数）

## V5安全模块（DeepSeek三轮审查通过，2026-05-07）

### 核心安全设计
**风险接受声明**: 主人已接受`--dangerously-skip-permissions`模式。安全等级与Hermes直接执行代码等同。

### 三层防护

| 层级 | 机制 | 文件 | 防护内容 |
|------|------|------|----------|
| L1 | `--disallowedTools` | core.py | SSH/AWS/GPG/ENV路径禁止读写EditWrite |
| L2 | `luban-command-guard.sh` | hook | Bash命令过滤：rm -rf/curl外传/重定向敏感路径 |
| L3 | 心跳追踪+通知 | hermes_integration.py | 连续3次失败降级+通知主人 |

### V5改动清单
1. **workdir放开** — `_validate_workdir()`只拒绝系统目录+敏感home目录，允许任意项目路径
2. **超时增大** — 120s → 300s
3. **--dangerously-skip-permissions** — 始终开启
4. **--disallowedTools** — SSH/AWS/GPG/ENV黑名单
5. **心跳追踪** — `heartbeat.json`记录连续失败，3次触发降级通知
6. **并行封装器** — `luban_parallel.py`支持多任务并行+git worktree隔离

### 已知限制
- python3/npm/git/pip执行能力 = 任意代码执行能力（不可禁用，否则鲁班无法工作）
- 命令白名单无法约束AI生成的代码行为（DeepSeek三轮审查结论）
- 如需更高安全等级，需引入Docker沙箱（后续可加，当前方案接受此风险）

### 调试笔记
常见问题见 `references/debug-notes.md`，包含：
- session_id为空的原因和正确提取方式
- workdir不存在导致CC静默失败的根因和修复
- diff分析在非git目录返回空的说明

**⚠️ MCP超时根因（2026-05-10）**：见 `references/mcp-env-filtering-debug.md` — `_build_safe_env()` 过滤API密钥导致luban_write_code超时。修复方法：config.yaml添加env配置段。

### 旧版安全模块（V3，保留）
| 漏洞 | 级别 | 修复方案 |
|------|------|---------|
| sys.path注入 | HIGH | 改用importlib.util绝对路径 |
| DepthGuard状态污染 | MEDIUM | 改用threading.local() |
| AtomicTransaction泄漏 | MEDIUM | atexit + 启动孤儿清理 |
| 目录权限755 | MEDIUM | 改为700 |

## 与Phoenix的关系

- **不动源码**：所有代码在`~/.hermes/luban/`，Phoenix升级不受影响
- **独立演进**：鲁班可单独升级
- **Skill接口**：Hermes通过`~/.hermes/skills/luban.md`发现并调用
- **反向调用**：CC也能调不死鸟的Skill（通过hermes_integration.py）

## Phoenix + 鲁班(Claude Code)融合方案

Claude Code已配置hermes MCP server（`~/.claude/mcp.json`中有`hermes`条目），天然支持Phoenix能力接入。

**推荐方案：Phoenix MCP Server**
- 把Phoenix核心能力（路由/记忆/进化/抗体/KG）封装成MCP server
- Claude Code通过`--mcp-config`或`~/.claude/mcp.json`加载
- Hermes通过plugin hook调用Phoenix完整能力
- 两套系统共享`~/.hermes/phoenix/data/`下的记忆数据——做什么两边都知道
- Claude Code的代码经验写回Phoenix记忆，Hermes下次也能用

**Claude Code已有记忆系统**：`~/.claude/memory/`（MD文件），但和Hermes记忆完全独立。融合后应统一到Phoenix的数据层。

**Claude Code调用参数**：
```bash
# 注入Phoenix记忆上下文
claude -p "任务描述" --append-system-file ~/.hermes/phoenix/data/memory/facts.json
# 使用自定义MCP配置
claude -p "任务描述" --mcp-config ~/.hermes/phoenix/mcp-config.json
```

## Phoenix MCP Server（方案B已实施）

Phoenix核心能力已封装为MCP Server，Claude Code通过`~/.claude/mcp.json`加载，实现Hermes和Claude Code双向记忆共享。

**架构**：
```
Claude Code ←(MCP stdio)→ phoenix_mcp_server.py ←(直接读)→ ~/.hermes/phoenix/data/
Hermes      ←(plugin hook)→ phoenix-full插件 ←(直接写)→ ~/.hermes/phoenix/data/
```
两边读写同一份JSON文件，做什么两边都知道。

**MCP Server文件**：
- `~/.hermes/phoenix/phoenix_mcp_server.py` (22KB) — 9个MCP工具
- `~/.hermes/phoenix/start_phoenix_mcp.sh` — 启动脚本（用hermes-agent venv，含mcp SDK 1.27.0）

**9个MCP工具**：
| 工具 | 功能 |
|------|------|
| phoenix_route | 任务路由决策（分析任务→推荐provider/model） |
| phoenix_memory_query | 搜索记忆（关键词匹配facts+L2+KG） |
| phoenix_memory_add | 写入记忆（自动写入facts.json+L2） |
| phoenix_kg_query | 知识图谱查询（搜索实体和关系） |
| phoenix_kg_wire | 知识图谱连线（添加实体/关系） |
| phoenix_evolution | 进化引擎（记录成功/失败/查询最佳provider） |
| phoenix_health | 系统健康检查 |
| phoenix_session | 会话管理（开始/结束/摘要） |
| phoenix_context | 获取完整上下文（facts+L2+KG+evolution摘要） |

**统一记忆架构（v3，DeepSeek三轮审查通过，2026-05-06）**：

四Agent共享记忆系统，单一SQLite后端 + MCP协议访问：

```
                    ┌─────────────────────────────────┐
                    │     memory.db (SQLite WAL)       │
                    │  busy_timeout=5000               │
                    │  facts/l2/kg/evolution           │
                    │  agent_id/importance/expires     │
                    │  version/updated_at/deleted_at   │
                    └──────────┬──────────────────────┘
                               │
              ┌────────────────┼────────────────┐
              │                │                │
    ┌─────────▼──────┐  ┌─────▼──────┐  ┌──────▼───────┐
    │ Phoenix MCP    │  │ Hermes     │  │ Windows CC   │
    │ Server (stdio) │  │ Phoenix    │  │ global-memory│
    │ 连接池+写锁    │  │ Plugin     │  │ MCP (SSH)    │
    │ 写超时10s      │  │ (通过MCP写)│  │ (SSH→MCP)   │
    └───┬────┬───┬───┘  └─────┬─────┘  └──────┬───────┘
        │    │    │            │               │
   ┌────▼┐ ┌▼──┐ ┌▼───┐  ┌───▼───┐     ┌─────▼─────┐
   │鲁班 │ │CC │ │Win │  │Hermes │     │Win Hermes │
   │(MCP)│ │(MCP)│Hermes│ │1号    │     │(派发任务) │
   └─────┘ └───┘ └────┘  └───────┘     └───────────┘
```

**关键设计决策**：
- MCP Server为唯一写入入口，所有Agent（含Hermes 1号）通过MCP写
- 降级策略：MCP不可用→只读模式，不写JSON（防裂脑）
- MEMORY.md变为SQLite的"启动快照缓存"，后台异步生成，原子替换
- SQLite WAL模式 + 连接池(2连接) + asyncio.Lock写锁 + 10s写超时
- 不用SSH ControlMaster（安全优先），Windows CC已有SSH长连接参数
- 迁移后立即删除JSON，不保留30天

**详细设计文档**：`references/unified-memory-architecture.md`

### Claude Code Hooks：Stop/SessionEnd（2026-05-09新增）

Claude Code 支持 Stop hook 和 SessionEnd hook，在任务完成时自动触发。

**配置位置**：`~/.claude/settings.json`（不是 mcp.json）

**Hook 脚本**：`~/.hermes/hooks/luban-stop-hook.sh`

**功能**：
- 任务完成时写入 `~/.hermes/luban/results/latest.json`（含 session_id/event/completed_at）
- 同时写入 `~/.hermes/luban/results/{session_id}.json`（session 级，防止并发覆盖）
- curl 通知 Hermes Gateway（非阻塞，最多3秒超时）
- Feature flag：`LUBAN_STOP_HOOK=0` 可禁用

**配置文件示例**：
```json
{
  "hooks": {
    "PreToolUse": [...],
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "bash /home/simon/.hermes/hooks/luban-stop-hook.sh",
            "timeout": 30
          }
        ]
      }
    ],
    "SessionEnd": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "bash /home/simon/.hermes/hooks/luban-stop-hook.sh",
            "timeout": 30
          }
        ]
      }
    ]
  }
}
```

**注意**：`settings.json` 权限必须为 644（不是 444 只读），否则 hook 不生效。

**⚠️ Hook协议字段名陷阱**（来源：noonafter逆向分析）：
- PreToolUse Hook返回参数改写必须用 `updatedInput`（不是`modifiedToolInput`），用错会被**静默忽略**不报错！
- 控制字段必须用 `permissionDecision`（不是`shouldProceed`），同理静默忽略
- 多个Hook存在"last writer wins"问题——后续Hook返回空`updatedInput`会覆盖前面Hook的参数改写
- 设计原则：关键业务逻辑应在MCP服务端实现，Hook更适合权限控制、日志记录和辅助优化
- 详见 `references/claude-code-hook-pitfalls.md`

**效果**：鲁班任务完成后 Hermes 无需轮询等待，直接读 `latest.json` 即可获取结果元数据。

**Claude Code配置**（`~/.claude/mcp.json`，必须用hermes-agent venv python3）：
```json
{
  "mcpServers": {
    "phoenix": {
      "command": "/home/simon/.hermes/hermes-agent/venv/bin/python3",
      "args": ["/home/simon/.hermes/phoenix/phoenix_mcp_server.py"],
      "env": {}
    }
  }
}
```
⚠️ 系统python3没有mcp SDK，必须用hermes-agent venv的python3，否则降级到6工具模式。见 `references/phoenix-mcp-debugging.md`。

**鲁班自动注入Phoenix上下文**：`LubanCore._get_phoenix_context(task)` 读取facts/L2/KG，通过`--append-system-prompt`注入到Claude Code的system prompt。这样Claude Code即使不调MCP工具也能感知共享记忆。

**双向记忆共享验证**：
- Claude Code通过MCP `phoenix_memory_add`写入 → Hermes通过`_get_phoenix_context`读取 ✅
- Hermes通过plugin hook写入 → Claude Code通过MCP `phoenix_memory_query`查询 ✅

**MCP Server开发陷阱**：
- facts.json格式是`{"facts": [...]}`，不是裸list——读取时必须`raw.get("facts", []) if isinstance(raw, dict) else raw`
- memory_l2.json格式是`{"category": ["item1", "item2"]}`（dict of lists），不是list of dicts
- MCP stdio模式：server从stdin读JSON-RPC，向stdout写JSON-RPC，stderr写日志
- ⚠️ 系统python3没有mcp SDK！必须用`/home/simon/.hermes/hermes-agent/venv/bin/python3`
- 测试MCP server：`echo '{"jsonrpc":"2.0","id":1,"method":"initialize",...}' | /home/simon/.hermes/hermes-agent/venv/bin/python3 phoenix_mcp_server.py`

**Claude Code CLI参数陷阱**：
- ❌ `--workdir` 不存在！Claude Code不支持此参数，会报`unknown option '--workdir'`
- ✅ 用 `--add-dir <path>` 添加允许访问的目录
- ✅ 用 `subprocess.run(cmd, cwd=<path>)` 设置实际工作目录
- ❌ `--model sonnet` 无Anthropic API key时会无限超时
- ✅ 不传`--model`让Claude Code用默认模型（当前是astron-code-latest via 讯飞）
- `--allowedTools` / `--allowed-tools` 两种写法都支持

## 并行用法（v5新增）

```python
from luban_parallel import LubanParallel

runner = LubanParallel(max_workers=3)
result = runner.run([
    {"task": "写用户服务模块", "workdir": "/path/to/project"},
    {"task": "写订单服务模块", "workdir": "/path/to/project"},
    {"task": "写通知模块", "workdir": "/path/to/project"},
])
print(f"成功: {result['summary']['success']}/{result['summary']['total']}")
```

CLI：
```bash
python3 ~/.hermes/luban/luban_parallel.py \
  --tasks "写前端:/path" "写后端:/path2" "写测试:/path3" \
  --parallel 3 --output /tmp/results.json
```

### ⚠️ 关键陷阱：delegate_task子agent配置（2026-05-09发现，2026-05-10纠正，2026-05-12修）

**现象**：`delegate_task`子agent报错 `API call failed after 3 retries`，日志显示 `Bearer None` 或模型不匹配。

**根因1（已修复）**：`_resolve_delegation_credentials()`函数（delegate_tool.py:2260）中，当`delegation.base_url`存在时，直接走base_url分支，**硬编码`provider=custom`**，完全忽略`delegation.provider`配置。

**根因2（2026-05-10纠正）**：鲁班分身应该用讯飞模型（和Hermes一样），不是MiniMax。之前配置MiniMax是错误的——鲁班分身=Claude Code CLI进程，它用讯飞端点。

**根因3（2026-05-12新发现并修复）**：当`override_acp_command`被设置时，delegate_tool.py第1013行强制`api_mode="chat_completions"`。但Claude Code subprocess需要`api_mode="anthropic_messages"`，导致401认证失败。

**修复代码**（delegate_tool.py第1013行）：
```python
# 修复前
effective_api_mode = "chat_completions"

# 修复后
effective_api_mode = "anthropic_messages"
```

**正确配置**：
```yaml
# ✅ 正确（鲁班分身用讯飞，和Hermes一样）
delegation:
  model: astron-code-latest
  provider: xfyun
  max_concurrent_children: 3
  max_spawn_depth: 1
  inherit_mcp_toolsets: true
  child_timeout_seconds: 600
  max_iterations: 300

# ❌ 错误（鲁班分身不是MiniMax）
delegation:
  model: MiniMax-M2.7-highspeed
  provider: custom:minimax
  base_url: https://api.minimaxi.com/anthropic  # ← 这行导致provider被硬编码为custom
```

**修复后验证**：
- 并行双鲁班分身：2个子agent同时调用`luban_write_code` → 42秒完成 ✅
- ⚠️ 修改config.yaml后需重启CLI进程才能生效（运行中进程缓存旧配置）

**Phoenix路由豁免**（已实施）：phoenix_full的`_on_session_start`和`_on_pre_api_request`中已加`_delegate_depth > 0`检测，子agent不被路由覆盖。

**相关文件**：
- `~/.hermes/config.yaml` delegation段 — 只保留model+provider
- `~/.hermes/hermes-agent/tools/delegate_tool.py:2236` — `_resolve_delegation_credentials()`
- `~/.hermes/hermes-agent/plugins/phoenix_full/__init__.py` — 子agent豁免路由

详细诊断过程见 `references/delegate-task-phoenix-bug.md`

## 已知问题排查

| 症状 | 原因 | 修复 |
|------|------|------|
| `Connection refused` on 18721 | PORT_GUARD未放行18721 | `sudo iptables -I PORT_GUARD -p tcp --dport 18721 -j ACCEPT` |
| luban.py log stats报错 | logs/目录不存在 | 首次调用会自动创建，或手动`mkdir -p ~/.hermes/luban/logs` |
| CLI --format参数位置错误 | argparse全局参数必须在子命令前 | `python3 luban.py --format json log stats`（不是`log stats --format json`） |
| health检查返回unavailable | Claude Code CLI未安装或不在PATH | 安装claude-code CLI |
| `工作目录不安全` | 访问SSH/GPG/AWS等敏感目录 | 已修复：v5只拒绝系统目录，workdir可访问任意项目 |
| `--workdir` 不存在 | Claude Code CLI不支持此参数 | 已修复：改用`--add-dir` + `cwd=` |
| `ModuleNotFoundError` | hermes_integration.py缺少import os | 已修复：v5已添加 |
| luban.write_code()返回exit code 1但文件已创建 | Claude Code CLI退出码不可靠——任务成功但返回非0 | **不要只看exit code**！必须检查实际文件是否创建。MCP Server的luban_write_code已处理此问题（检查stdout内容而非exit code） |
| `luban_write_code()`返回"Reached max turns (3)" | stdin管道问题导致MCP工具超时，实际代码未执行 | 对**纯文本/版本号/元数据修改**（不改逻辑），直接用`execute_code`的Python `open()`绕过鲁班。验证方法：`ls`确认文件确实未修改。对逻辑修改仍必须走鲁班修复后重跑 |
| `luban_write_code()`超时(>120s) | 大文件多改动任务超出默认timeout | 用`execute_code`的Python `str.replace()`逐段修改.py文件。**必须**：1)每次replace后`py_compile.compile()`验证语法 2)`importlib.util.spec_from_file_location()`验证加载 3)注意多replace可能互相影响产生dangling else/缩进错误 |
| MCP server日志大量pydantic验证错误 | MCP SDK版本不兼容，method路由字段结构变化 | 暂不影响功能；后续需同步升级mcp_server.py对齐SDK版本 |
| 修改 `~/.claude/settings.json` 报 Permission denied | 文件权限是 0444（只读），Claude Code 无法写入 | `sudo chmod 644 ~/.claude/settings.json` 后再修改 |
| 鲁班启动慢，想用常驻进程加速 | **stream-json常驻模式实测更慢**（44s vs 19s代码任务），瓶颈在API调用不在进程启动。但用户反馈整体流程仍慢——根因是MCP调用链路开销+白名单配置+目录创建等前置步骤，不是Claude Code进程启动本身。优化方向：1)减少前置步骤 2)MCP Server预热 3)白名单预配置常见目录 | 保持subprocess.run + -p模式，已是最优解。详见 `references/claude-code-persistent-mode-test.md` |

## Hermes Plugin Hook架构要点

**`pre_llm_call` hook**（每轮对话前触发）：
- 接收参数：`session_id`, `user_message`, `conversation_history`, `is_first_turn`, `model`, `platform`, `sender_id`
- 返回值：`{"context": "注入到用户消息的文本", "model": "覆盖模型名"}` — context注入到用户消息（非system prompt），model覆盖当前轮模型
- model覆盖是2026-05-06新增的支持（run_agent.py 10463行），Phoenix路由决策现在可以通过此机制切换模型

**`pre_api_request` hook**（每次API调用前触发）：
- 接收参数：`task_id`, `session_id`, `model`, `provider`, `base_url`, `api_mode`, `approx_input_tokens`等
- 返回值：`{"model": "覆盖模型名"}` — 原生支持model覆盖
- 注意：没有`conversation_history`，不适合做深度压缩

**`post_api_request` hook**（每次API调用后触发）：
- 接收参数：`model`, `provider`, `api_duration`, `usage`, `finish_reason`等
- 用于进化引擎记录、token追踪、错误处理

**压缩功能架构限制**：
- 微压缩：hook没有传入tool result内容，无法在plugin层实现
- 深度压缩：hook不能修改messages列表，只能检测+记录
- 解决方案：需要Hermes核心支持`compressed_messages`返回值字段

| `No module named 'phoenix.integration'` | 插件sys.path只有PHOENIX_DIR，缺少HERMES_HOME | 已修复：同时添加HERMES_HOME和PHOENIX_DIR到sys.path |
| `locals().get("_route_model")` 不稳健 | locals()在函数体内行为不一致 | 已修复：函数开头初始化`_route_model = None`，直接`if _route_model:`检查 |

## 已知待修问题（2026-05-12更新）

完整修复清单：`~/.hermes/fix_manifest_v2.md`

### P0: 鲁班默认模型 ✅ 已修复（2026-05-06）
- core.py中6处硬编码`model="sonnet"` → 全部替换为`LUBAN_CONFIG["default_model"]`或空字符串
- `DEFAULT_MODEL = os.environ.get("LUBAN_MODEL", "astron-code-latest")`
- `_run`方法：`effective_model = model or LUBAN_CONFIG["default_model"]`，空时不传`--model`
- `resume`方法：移除hardcoded `--model sonnet`
- `LubanTask` dataclass：`model: str = ""`（空字符串，运行时从LUBAN_CONFIG取）
- 环境变量`LUBAN_MODEL`作为紧急逃生舱

### P1: Phoenix路由 ✅ 已修复（2026-05-06）
- 插件`_on_pre_llm_call`路由决策后返回`model`字段（之前只返回`context`）
- Hermes `run_agent.py` 10463行：`pre_llm_call` hook结果处理增加`model`字段消费（8行新增）
- 与`pre_api_request`的model覆盖逻辑对齐
- 验证：日志中搜`pre_llm_call hook model override`确认触发

### P2: Phoenix主类属性 ✅ 已确认无需修复
- `micro_compactor`、`deep_compactor`、`sandbox_manager`、`workflow_engine` 都已在`__init__`中初始化
- 原因：之前误判为"未挂载"，实际是hook中没有调用这些属性（属于P3范围）

### P3: 压缩功能集成 ✅ 已完成（2026-05-06）
- 深度压缩检查逻辑已加入`pre_llm_call`（4层保护：配置开关+轻量预检+压缩率+异常兜底）
- `deep_compact.enabled`默认配置已从`True`改为`False`（config.py第130行，DeepSeek审查要求）
- **架构限制**：plugin hook不能修改messages列表，深度压缩只能检测+记录日志
- 微压缩同理：hook没有传入tool result内容，需Hermes核心集成
- TODO: 等Hermes支持`compressed_messages` hook返回值后启用实际压缩

### P4: 沙箱/工作流 ✅ 已标记实验性（2026-05-06）
- 需Docker支持才能安全激活沙箱
- Phoenix配置`config.py`新增`experimental`段：`{"sandbox": True, "workflow": True}`
- `phoenix.py`初始化时打印警告日志：`⚠️ 沙箱模块/工作流模块: 实验性功能，未稳定`
- 配置项可通过`experimental.sandbox`/`experimental.workflow`控制

### T7: 鲁班MCP调用慢 ✅ 大部分已解决（2026-05-11）
- stdin超时3秒 = SDK误报，不影响功能
- 冷启动3秒 vs 任务执行30-180秒 = 占比<5%，不是瓶颈
- invoke_hook自动discovery修复 → Agent子进程守卫生效 ✅
- stream-json常驻模式实测更慢(44s vs 19s)，保持subprocess模式 ✅
- 遗留：MCP SDK pydantic验证错误日志（不影响功能）

### T8: 守卫被绕过 ✅ 大部分已解决（2026-05-11）
- `execute_code`已加入`_LUBAN_GUARDED_TOOLS` ✅
- AST分析检测`open(path,'w'/'a')`和`Path().write_text()` ✅
- invoke_hook自动discovery修复 → 新进程首次hook自动生效 ✅
- 遗留绕过路径（低频）：terminal中`python -c "open('x.py','w')..."`不被正则匹配
- 遗留：Windows Hermes缺course-correct插件（跨节点同步问题，见references/plugin-cross-node-sync.md）
- 当前拦截率~95%

## 鲁班二号（Windows端Claude Code）端到端验证（2026-05-09）

**状态：✅ 已通** — Windows端Claude Code 2.1.128可正常创建代码文件。

### 前置条件（必须满足）

1. **Linux端xunfei-proxy必须监听0.0.0.0**（不是127.0.0.1）
   - 修改 `/home/simon/.claude/xunfei-proxy.py` 最后一行：`ThreadingHTTPServer(('0.0.0.0', PORT), H)`
   - 重启：`systemctl --user restart xunfei-proxy`
   - 验证：`ss -tlnp | grep 18721` 应显示 `0.0.0.0:18721`

2. **Windows端settings.json的base_url必须指向Linux**
   - `ANTHROPIC_BASE_URL: "http://192.168.0.194:18721"`（不是localhost:18721！）
   - `base_url: "http://192.168.0.194:18721"`（顶层字段也要改）
   - 修改方式：**必须用Python脚本**，不能用PowerShell（见下方踩坑）

3. **1号防火墙PORT_GUARD已放行18721**（已配置）

### Windows端Claude Code调用方式

```bash
# 通过SSH调用（最可靠）
ssh Administrator@192.168.0.107 'powershell -Command "& claude -p \"Create formatter.py with format_currency and format_percentage\" --dangerously-skip-permissions 2>&1"'

# 简单任务约30-60秒，复杂任务可能需要2-3分钟
# 必须给足够超时（180秒+）
```

### ⚠️ 踩坑：PowerShell Set-Content会加BOM破坏JSON

**问题**：用PowerShell的`Set-Content`写settings.json后，Python的`json.load()`报`JSONDecodeError: Expecting value: line 1 column 1 (char 0)`。
**根因**：PowerShell的`Set-Content -Encoding UTF8`会加UTF-8 BOM（EF BB BF），Python的`json.load()`不识别BOM。
**修复**：用Python脚本修改Windows端JSON文件：

```bash
# 1. 本地写Python脚本
cat > /tmp/fix_settings.py << 'EOF'
import json
path = r"C:\Users\Administrator\.claude\settings.json"
with open(path, "r", encoding="utf-8-sig") as f:  # utf-8-sig自动处理BOM
    d = json.load(f)
d["env"]["ANTHROPIC_BASE_URL"] = "http://192.168.0.194:18721"
d["base_url"] = "http://192.168.0.194:18721"
with open(path, "w", encoding="utf-8") as f:  # 写回时不加BOM
    json.dump(d, f, indent=4, ensure_ascii=False)
print("Updated")
EOF

# 2. SCP到Windows
scp /tmp/fix_settings.py Administrator@192.168.0.107:C:/Users/Administrator/fix_settings.py

# 3. 远程执行
ssh Administrator@192.168.0.107 "python C:/Users/Administrator/fix_settings.py"
```

### ⚠️ 踩坑：SSH单引号嵌套PowerShell

SSH命令中嵌套PowerShell的引号极难正确转义。**永远不要在SSH命令行内联复杂PowerShell**，改用：
1. 写Python脚本 → SCP → 远程执行（最可靠）
2. 写.ps1脚本 → SCP → `powershell -ExecutionPolicy Bypass -File script.ps1`

### 跨节点并行现状

| 方式 | 状态 | 说明 |
|------|------|------|
| LubanParallel（同机器线程池） | ✅ | 只在Linux端，ThreadPoolExecutor并行多个CC进程 |
| 鲁班一号+鲁班二号跨节点并行 | ⚠️ 手动 | 需Hermes分别调Linux luban + SSH到Win CC，无自动编排 |
| delegate_task子agent并行 | ⚠️ 需重启CLI | 根因：鲁班分身应用讯飞(不是MiniMax)，config.yaml已改为provider=xfyun+model=astron-code-latest，但运行中CLI进程缓存旧配置需重启生效 |

**当前跨节点并行只能串行执行**：先调Linux luban，再SSH调Win CC。真正并行需要修好delegate_task或建跨节点调度层。

### 性能对比

| 指标 | 鲁班一号(Linux) | 鲁班二号(Win) |
|------|----------------|---------------|
| 简单任务延迟 | 13-26秒 | 30-60秒 |
| 复杂任务延迟 | 30-51秒 | 60-120秒 |
| API链路 | 本地proxy(127.0.0.1:18721) | SSH→Linux proxy(192.168.0.194:18721) |
| 网络开销 | 无 | 每次请求经SSH+局域网 |

## 多智能体调度架构（v5.4 规划中）

Hermes转型为**指挥官/架构师**，不做具体执行。任务派发给专业智能体。

### 智能体舰队

| Agent ID | 名称 | 位置 | 角色 |
|----------|------|------|------|
| luban-1 | 鲁班一号 | Linux (192.168.0.194) | 代码执行(Linux) |
| luban-2 | 鲁班二号 | Windows (192.168.0.107) | 代码执行(Win) |
| h3 | Hermes三号 | Windows (192.168.0.107) | Win运维/远程控制 |
| deepseek | DeepSeek | API | 方案论证 |
| hermes | Hermes主控 | Linux | 指挥官/架构师 |

### 核心原则：派发给本地智能体，不要SSH远程执行

**❌ 错误做法**：Hermes在Linux上SSH到Windows执行PowerShell命令（每条命令=1次工具调用往返，慢+费token+容易断）
**✅ 正确做法**：Hermes写MD任务描述→派发给h3（Win Hermes）→h3本地执行→报告结果

用户原则：**成功率 > 效率 > 成本 > 便利性**

### 任务类型→智能体映射

| 任务类型 | 目标Agent | 原因 |
|----------|-----------|------|
| 代码编写/修改(Linux) | luban-1 | 本地CC+RTK，无SSH开销 |
| 代码编写/修改(Win) | luban-2 | 本地执行，无需Linux→Win SSH |
| 代码审查 | luban-1或2（交叉） | 不同作者审查 |
| Linux运维 | luban-1 | 直接shell |
| Windows运维 | h3 | PowerShell原生 |
| 方案论证 | deepseek | API调用，无执行 |
| 测试执行 | luban-1/2 | rtk test省90% token |
| 浏览器自动化 | h3或luban-1 | 看目标站点 |
| 跨节点协调 | hermes | 只有指挥官能编排 |
| 报告生成 | hermes | 汇总，非执行 |

### 状态反馈（3级：开始→进展→完成）

Hermes不需要完整日志，只需要里程碑：
- **STARTED**: 智能体开始执行
- **IN_PROGRESS**: 关键子步骤完成（含进度%）
- **COMPLETED**: 所有步骤完成，验证通过
- **FAILED**: 执行失败
- **BLOCKED**: 需外部输入（验证码等）

### 通信语言标准

- Agent间：英文+JSON结构化（省token、无歧义）
- Agent→用户：中文
- Claude Code任务描述：中文（CC理解中文更好）
- 状态报告：英文（机器可读）

详细设计见 `references/multi-agent-orchestration.md`

## 参考文档

- [invoke_hook自动Discovery修复](references/invoke-hook-auto-discovery-fix.md) — **2026-05-11新增**：Agent子进程hooks为空的根因+3行修复+T7/T8合并分析+测试陷阱(/tmp在EXEMPT_PREFIXES中)
- [tmp豁免前缀导致守卫绕过根因](references/tmp-exemption-bypass-bug.md) — **2026-05-12新增**：完整诊断链路+三层验证方法+修复代码
- [外部工具集成教训：AgentAPI案例](references/external-tool-integration-lessons.md) — 2026-05-11：DeepSeek论证通过但落地失败的AgentAPI集成过程，沉淀"快速验证原则"和"最小改动原则"，含讯飞代理环境下Claude行为差异分析

- [Hermes插件跨节点同步](references/plugin-cross-node-sync.md) — **2026-05-11新增**：Windows Hermes缺course-correct/task-tree-sync插件的根因、base64+certutil传输方案、PowerShell New-Item创建目录、config.yaml更新步骤

- [鲁班MCP Server超时根因](references/mcp-env-filtering-debug.md) — **`_build_safe_env()`过滤API密钥导致超时**，含完整诊断链路和修复方案（config.yaml添加env段）
- [Phoenix Plugin运行时Bug修复记录](references/phoenix-plugin-bugs.md) — phoenix-full插件的TokenTracker/深度压缩/路由等bug及修复
- [修复清单v2](references/fix-manifest-v2.md) — DeepSeek审查通过的完整修复计划（P0-P4优先级+日志路径）
- [四Agent统一记忆架构v3](references/unified-memory-architecture.md) — SQLite共享记忆后端设计（DeepSeek三轮审查通过）
- [鲁班并行封装器](references/luban-parallel-usage.md) — luban_parallel.py API详解与并行策略
- ~~[luban-guard v3.2升级记录](references/guard-v3.2-upgrade.md)~~ — **已废弃**：Guard于2026-05-09永久移除，此文档仅作历史参考
- [Phoenix MCP Server降级模式诊断](references/phoenix-mcp-debugging.md)
- [MiniMax API Key 401 排查](references/minimax-api-key-401-debug.md) — sk-cp- key格式、systemd环境变量、authHeader问题
- [delegate_task子agent模型覆盖bug诊断](references/delegate-task-phoenix-bug.md) — phoenix_full插件拦截子agent模型路由导致delegate_task失败的完整诊断与修复方案
- [delegate_task subF根因诊断](references/delegate-task-subf-debug.md) — 两层根因：${MINIMAX_API_KEY}字面量未展开 + base_url被auxiliary重写。含诊断方法、修复代码、验证状态
- [鲁班路由拦截DeepSeek三轮审查](references/luban-routing-deepseek-review.md) — 2026-05-09：根因诊断(import缺失)+三轮对抗审查结论+已知绕过路径+Claude Code社区灵感
- [鲁班MCP Server设计（方案B v7）](references/luban-mcp-server-design.md) — DeepSeek 7轮审查通过的MCP Server方案，解决非CLI会话无法调用鲁班的核心问题。含完整安全设计、漏洞链迭代过程、实施步骤
- [鲁班例外(e)详解：npm/pip dist产物配置性修改](references/luban-exception-e-dist-products.md) — 例外(e)的完整判断标准、实际案例（skill-hub host绑定修改）、course-correct插件同步更新、长期方案
- [STT服务项目笔记](references/stt-service-notes.md) — 3号Win STT服务(9977端口)的功能改进方案、踩坑记录、鲁班介入时机
- [多智能体调度架构](references/multi-agent-orchestration.md) — Hermes指挥官模式、智能体舰队、任务派发协议、状态反馈机制、通信语言标准
- [Claude Code Hook开发踩坑](references/claude-code-hook-pitfalls.md) — noonafter逆向分析：PreToolUse字段名陷阱(updatedInput vs modifiedToolInput)、链式覆盖("last writer wins")、System Prompt逆向、MCP输出清洗策略
- [AI技术博主知识源评估](references/ai-tech-blogger-evaluation.md) — S/A/B/C分级评估：noonafter(S)、Sankalp(S)、Anthropic Blog(S)、Thomas Landgraf(A)、Cole Medin(A)等14个博主的可提取优化点+扫描频率建议
- [Claude Code常驻模式实测](references/claude-code-persistent-mode-test.md) — 2026-05-11：stream-json常驻模式实测数据，证明常驻进程比每次新进程更慢（44s vs 19s），瓶颈在API调用不在进程启动

## 支持文件

- `scripts/luban-command-guard.sh` — Bash命令安全过滤（可直接修改BLOCKED_PATTERNS扩展）
- `scripts/luban_parallel_runner.sh` — 并行任务CLI封装（参考实现）
- `scripts/verify-luban-mcp.sh` — 鲁班MCP Server健康检查脚本（6项检查：文件存在+config注册+gateway子进程+MCP工具+JSON-RPC+health_check）
