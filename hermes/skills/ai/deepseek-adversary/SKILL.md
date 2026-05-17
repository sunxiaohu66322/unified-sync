---
name: "deepseek-adversary"
description: "DeepSeek对弈引擎v3 — 5模式场景化路由：头脑风暴(Flash)、对抗头脑风暴(Pro)、漏洞审查(Pro)、互相印证(Pro两阶段)、代码审查(Pro)。专注系统稳定性：崩溃、死循环、数据丢失、改A坏B。不关注网络安全。非直接执行的思考类任务必须先过DeepSeek"
---

# DeepSeek 对弈引擎 v3 — 5模式场景化路由

## 核心升级（v3）

v3从v2进化，解决了DeepSeek第一轮审查发现的3个Critical漏洞：

| 漏洞 | 修复 |
|------|------|
| Critical#1: 跨验证污染 | 两阶段交互（先独立分析→再对比） |
| Critical#2: 场景分类不可靠 | 显式模式选择+安全路由规则 |
| Critical#3: 跨验证无前置检查 | hermes_file强制检查 |

## 核心理念

DeepSeek对弈引擎通过5模式系统，为不同场景提供最适合的模型和稳定性审查策略：

| 模式 | 模型 | DeepSeek角色 | 适用场景 |
|------|------|-------------|---------|
| 🧠 头脑风暴 | Flash | 共创伙伴 | 方案前探索、创意发散 |
| ⚔️ 对抗头脑风暴 | Pro | 稳定性质检员 | 早期想法的压力测试 |
| 🛡️ 漏洞审查 | Pro | 稳定性质检员 | 方案全面审查、找稳定性bug |
| 🔍 互相印证 | Pro(两阶段) | 独立审查者 | Hermes和DeepSeek独立分析后对比 |
| 💻 代码审查 | Pro | 代码审计员 | 代码bug、稳定性问题 |

## 显式模式选择（Critical#2修复）

**安全路由规则**：任何review/audit/安全类任务永远用Pro。（注：此处"安全"指系统运行安全，不是网络安全）

### 调用方式

```bash
# 默认：漏洞审查（Pro）
python3 ds_review_runner.py prompt.txt output.txt

# 指定模式
python3 ds_review_runner.py prompt.txt output.txt --mode brainstorm
python3 ds_review_runner.py prompt.txt output.txt --mode brainstorm-attack
python3 ds_review_runner.py prompt.txt output.txt --mode review
python3 ds_review_runner.py prompt.txt output.txt --mode cross-validate --hermes-file hermes.txt
python3 ds_review_runner.py prompt.txt output.txt --mode code-review

# 指定effort
python3 ds_review_runner.py prompt.txt output.txt --mode review --effort max
```

### 模式选择指南

| 场景 | 推荐模式 | 理由 |
|------|---------|------|
| 无想法，需要发散创意 | 🧠 头脑风暴 | Flash快速生成 |
| 有初步想法，需要挑战假设 | ⚔️ 对抗头脑风暴 | Pro深度挑战 |
| 有正式方案，需要全面审查 | 🛡️ 漏洞审查 | Pro两阶段对抗 |
| 关键决策需要第二意见 | 🔍 互相印证 | 两模型独立分析 |
| 审查代码变更 | 💻 代码审查 | 稳定性视角审计 |

### 安全路由规则

**永远不用Flash的任务**：
- 稳定性审查、漏洞发现
- 风险评估、故障分析
- 架构设计审查
- 代码审计

**永远不用Flash的关键词**：
- "审查"、"审计"、"检查"
- "稳定"、"崩溃"、"死循环"
- "验证"、"确认"、"评估"

## 模式1：🧠 头脑风暴（Flash）

**触发**：方案前探索阶段，需要发散性创意
**模型**：deepseek-v4-flash

**⚠️ 重要限制**：
- Flash不支持thinking mode，不启用reasoning_effort
- Flash的可行性评估是**初步的**，不能作为最终决策依据
- 必须标注"⚠️ 初步创意，未经深度验证"

**系统提示词**：
```
You are a creative problem-solving partner. Help explore solution space by:
1. Generating 3-5 alternative approaches (divergent thinking)
2. For each approach, provide a ONE-LINE feasibility note (preliminary, not definitive)
3. Identifying hidden constraints and assumptions
4. Recommending the most promising direction with brief reasoning
Be concise and practical. Focus on actionable insights, not theoretical perfection.
Output format: bullet points, each approach in 2-3 lines max.
```

**输出格式**：
```
⚠️ 初步创意（Flash快速生成，未经深度验证）

## 方案探索
1. [方案A] — 可行性初评：[一句话]
2. [方案B] — 可行性初评：[一句话]
3. [方案C] — 可行性初评：[一句话]

## 隐藏约束
- [约束1]
- [约束2]

## 推荐方向
[推荐及理由]
```

## 模式2：⚔️ 对抗头脑风暴（Pro）

**触发**：早期想法需要对抗性挑战，但还没有正式方案
**模型**：deepseek-v4-pro

**系统提示词**：
```
You are a STABILITY stress-tester for early-stage ideas. Your job:
1. Challenge every assumption that could lead to crashes, hangs, or data loss
2. Identify the 3-5 most likely FAILURE modes (not security exploits):
   - Will it crash under edge cases?
   - Can it enter infinite loops or deadlocks?
   - Can a bug cascade and break other parts of the system?
   - Can it accidentally delete or corrupt data?
   - Will it consume unbounded resources (memory, disk, CPU)?
3. Propose specific scenarios where the idea breaks in NORMAL operation
4. Suggest concrete fixes for each failure mode
5. Rate overall reliability: HIGH risk / MEDIUM risk / LOW risk
Be constructive but ruthless about stability. Better to kill a fragile idea early.
```

**输出格式**：
```
## ⚔️ 对抗性挑战

### 假设质疑
1. [假设1] — 为什么可能不成立：[论证]
2. [假设2] — 为什么可能不成立：[论证]

### 失败模式
1. [失败模式1] — 概率：高/中/低，影响：严重/中等/轻微
2. [失败模式2] — ...

### 潜在风险点
1. [风险点1] — [具体描述]
2. [风险点2] — [具体描述]

### 缓解建议
1. [针对失败模式1的缓解]
2. [针对失败模式2的缓解]

### 总体可行性评级：🔴/🟡/🟢
```

## 模式3：🛡️ 漏洞审查（Pro）

**触发**：方案/计划/代码已起草，需要全面稳定性审查
**模型**：deepseek-v4-pro（深度推理 + thinking mode）

### 工作流程

#### 第零阶段：GitHub方案搜集
在开始对抗迭代之前，搜索GitHub相关开源方案：
```bash
web_search: site:github.com [关键词]
```

#### 第一阶段：方案解析
提取核心假设、关键逻辑链、依赖关系，标记潜在薄弱环节

#### 第二阶段：全面审查
从以下维度进行攻击：
- **逻辑漏洞**：推理链条是否有跳跃？
- **边界条件**：极端情况下方案是否崩溃？
- **隐含假设**：哪些假设没有被明确说明？
- **改A坏B**：修改一处会不会把其他功能搞坏？
- **死循环/超时**：会不会卡住不动？
- **回滚方案**：执行失败能否回退？

#### 第三阶段：迭代完善
每轮审查后更新方案，直到连续2轮无🔴高风险

**⚠️ 迭代终止规则**：
- 同一套方案最多3轮设计审查
- 复杂实现方案可能需要4-5轮
- 安全类方案可能需要7+轮

### 系统提示词
```
You are the DeepSeek stability reviewer.
Find ALL bugs and design flaws that could cause the system to CRASH, HANG, LOSE DATA, or GO CRAZY.
Be strict but fair. If fixes are solid, acknowledge it.
```

## 模式4：🔍 互相印证（Pro两阶段）

**触发**：Hermes和DeepSeek需要各自独立分析同一问题，然后对比结论
**模型**：deepseek-v4-pro（两阶段交互）

### ⚠️ 关键设计：两阶段交互（防污染）

**阶段1：DeepSeek独立分析**
- 只发送原始问题（不含Hermes的结论）
- DeepSeek生成自己的独立分析和结论
- 保存阶段1输出

**阶段2：对比分析**
- 发送DeepSeek阶段1输出 + Hermes分析
- 让DeepSeek对比两份分析，找共识和分歧
- 输出统一结论

### 前置条件（Critical#3修复）

**必须提供Hermes分析文件**：
```bash
python3 ds_review_runner.py prompt.txt output.txt \
    --mode cross-validate --hermes-file hermes_analysis.txt
```

runner会自动检查hermes_file是否存在，不存在则报错退出。

### 阶段1系统提示词
```
You are an independent analyst. Analyze the following problem from scratch.
Provide your own analysis, reasoning, and conclusions.
Do NOT consider or reference any other analysis — this must be purely your own thinking.
```

### 阶段2系统提示词
```
You are a meta-analyst. Below are two independent analyses of the same problem:
1. YOUR analysis (from the previous step)
2. HERMES's analysis

Your task:
1. Identify agreements between the two analyses
2. Identify disagreements — for each, explain which reasoning is more sound and why
3. Identify blind spots that either side missed
4. Produce a unified conclusion incorporating the best of both analyses
```

**输出格式**：
```
## 🔍 互相印证报告

### 共识点
1. [共识1]
2. [共识2]

### 分歧点
1. [分歧1] — DeepSeek认为X，Hermes认为Y — 更合理的判断：[理由]

### 盲点
1. [DeepSeek遗漏的] — [Hermes覆盖了]

### 统一结论
[综合两方最佳推理的最终结论]
```

## 模式5：💻 代码审查（Pro）

**触发**：审查代码变更、PR、实现细节
**模型**：deepseek-v4-pro（深度推理）

**⚠️ 审查重点**：稳定性、崩溃风险、数据完整性、改A坏B、内存泄漏、超时死循环。不关注网络安全。

**系统提示词**：
```
You are a senior code auditor focused on STABILITY and RELIABILITY. Review the code for:
1. Logic bugs and edge cases that cause CRASHES or WRONG BEHAVIOR
2. Data integrity issues — can data be lost, corrupted, or accidentally deleted?
3. Cascading failures — can a bug here break other components? (改A坏B)
4. Infinite loops, deadlocks, or hangs — can the system get stuck?
5. Resource leaks (memory, file handles, connections)
6. Error handling gaps — what happens when things go wrong?
7. Performance issues (N+1 queries, unnecessary allocations, unbounded growth)
Rate each finding: CRITICAL (crash/data loss) / MEDIUM (degraded behavior) / LOW (minor)
Rate with crash/data-loss impact in mind, not just code quality.
Provide specific fix suggestions with code examples.
```

**输出格式**：
```
## 💻 代码审查报告

### 🔴 Critical
1. [漏洞描述] — 触发方式：[具体描述] — 修复：[代码示例]

### 🟡 Medium
1. [问题描述] — 修复建议

### 🟢 Low
1. [改进建议]

### 整体评估
[整体稳定性评估]
```

## 上下文传递规范

每次调用DeepSeek时，必须提供完整上下文：

```
## 环境上下文
- 节点：1号Linux / 3号Windows
- 系统状态：[内存/磁盘/关键服务]

## 问题背景
[为什么需要做这个决策]

## 待审方案
[具体步骤/代码/配置]

## 已知约束
[不能动的东西、限制条件]

## 历史教训
[之前踩过的坑]
```

## 思考强度（--effort参数）

### 快速参考

| 场景 | Effort |
|------|--------|
| 小配置修改、<50行 | high |
| 中等复杂度、首次审查 | high→可能升级max |
| 涉及支付/认证/加密/数据库迁移 | max |
| 代码变更>500行或涉及>3文件 | max |
| 之前轮次发现过高危漏洞 | max（锁定） |

### 指定effort
```bash
# 默认high
python3 ds_review_runner.py prompt.txt output.txt

# 指定max
python3 ds_review_runner.py prompt.txt output.txt --effort max
```

## 已知工具陷阱

### 代码与文档必须同步（2026-05-11 教训）

**问题**：修复记录在SKILL.md里，但代码实际没改。

本轮发现：SKILL.md明确写了"Path安全：realpath vs abspath"陷阱，审查记录也标记N-2已修复。但实际检查`ds_review_runner.py` L199-200，发现`data_dir`和`resolved`用的仍是`os.path.normpath()`而非`os.path.realpath()`。

**教训**：安全修复只写在文档里不算完成。必须在修复SKILL.md的同一轮会话中验证代码确实包含该修复。

**验证流程**：
```
1. 读SKILL.md找到修复描述
2. 读runner脚本对应代码行
3. 确认代码行确实包含修复（不是旧代码）
4. 运行边界测试验证（如symlink逃逸测试）
```

**危险模式**："修复已记录" ≠ "修复已实施"。

### 安全修复必须被调用（2026-05-11 教训）

**常见错误模式**：安全函数已定义，但调用方没有使用。

第2轮审查发现：`_validate_hermes_file()` 函数存在，但 `run_cross_validate()` 没有调用它，导致 C-4/L-1 漏洞仍然存在。

**教训**：定义安全函数不够，必须确保调用方真正使用它。

### Path安全：realpath vs abspath

**安全敏感的路径操作必须用 `os.path.realpath()`，不是 `abspath()`**

- `abspath()`：不解析符号链接，`../` 遍历仍可通过
- `realpath()`：解析所有符号链接，返回规范化的绝对路径

示例：
```python
# 错误：符号链接可绕过
resolved = os.path.abspath(user_input)

# 正确：彻底解析
resolved = os.path.realpath(user_input)
```

### Flash模型限制

- 不支持thinking mode，不设置reasoning_effort
- 只能用于brainstorm模式（安全限制）
- 可行性评估不可信，必须验证

### DeepSeek API `reasoning_content` vs `reasoning` 字段陷阱（2026-05-12）

DeepSeek API 返回的思考内容字段名**因模型而异**：
- `deepseek-reasoner` / `deepseek-v4-pro`：返回 `reasoning`
- 部分旧模型或兼容端点：可能返回 `reasoning_content`

**保险写法**（ds_review_runner.py 已采用）：
```python
reasoning = msg.get('reasoning', '') or msg.get('reasoning_content', '') or ''
```
同时检查两个字段名，优先取 `reasoning`。

**教训**：API 字段名应以实际返回为准，不能假设文档永远正确。2026-05-12 发现 ds_review_runner.py 旧版只检查 `reasoning_content` 导致思考内容丢失。

### 互相印证两阶段调用

- 必须分两次API调用
- 不能合并为一次（会污染）
- 必须提供hermes_file（前置检查）

### delegate_task调用DeepSeek不可靠

`delegate_task`子agent调用DeepSeek超时，推荐用`execute_code`写Python脚本调API。

### TOCTOU防护：返回内容而非路径

验证函数验证了文件安全后，调用方再次 `open()` 会引入 TOCTOU（Time-of-check to time-of-use）竞态。

**最佳实践**：验证函数返回内容，不返回路径。调用方直接使用内容，避免二次打开。

```python
# 错误：TOCTOU窗口
def validate(path):
    check(path)  # 验证
    return path  # 返回路径
content = open(validate(path)).read()  # 二次打开

# 正确：无TOCTOU
def validate(path):
    check(path)  # 验证
    return open(path).read()  # 返回内容
content = validate(path)  # 直接使用
```

### PTY编码问题

通过terminal调用API时，输出中文字符会报UnicodeEncodeError。推荐用`execute_code`工具。

### ds_review_runner.py超时无输出（2026-05-12 教训）

**现象**：`ds_review_runner.py`运行300秒后超时，输出文件为空，进程已退出。

**根因**：runner脚本内部可能有未捕获的异常或API连接问题导致静默失败。

**替代方案**：直接用`execute_code`写Python脚本调DeepSeek API：
```python
import requests
api_key = open("/home/simon/.hermes/.env").read()  # 解析DEEPSEEK_API_KEY
resp = requests.post("https://api.deepseek.com/v1/chat/completions", json=payload, headers=headers, timeout=180)
```

**API Key获取方式**：
- 文件：`/home/simon/.hermes/.env`，字段：`DEEPSEEK_API_KEY=sk-xxx`
- 文件：`/home/simon/.hermes/secrets.env`，同上
- 模型名：`deepseek-chat`（不是`deepseek-v4-pro`，后者在API端不存在）
- Base URL：`https://api.deepseek.com/v1/chat/completions`

**注意**：讯飞端点(`maas-api.cn-huabei-1.xf-yun.com`)的模型名与DeepSeek官方不同，`deepseek-v4-pro`在讯飞端点可能返回`Model Not Found`。

### DeepSeek输出无限循环陷阱（2026-05-12 教训）

**现象**：当prompt中包含长列表（如文件扩展名列表）时，DeepSeek会陷入无限重复循环，输出被截断且内容无效。

**示例**：prompt中包含"拦截扩展名：.py .js .ts ..."的完整列表，DeepSeek开始重复输出".py-version .js-version ..."直到max_tokens耗尽。

**规避方法**：
1. **不要在prompt中包含长列表**——用"等"或"等常见代码文件扩展名"代替完整列表
2. **限制max_tokens**——设为4000而非8000，减少浪费
3. **精简prompt**——每点限制200字以内，避免触发重复生成模式
4. **分段调用**——复杂问题拆成多个精简prompt，而非一个大prompt

## 死胡同自动触发（2026-05-12新增，已落地）

当Hermes在执行代码任务时陷入死胡同，course-correct插件v6.0会自动调用DeepSeek做方案重评估，而不需要主人手动触发。

**实现位置**：`plugins/course-correct/__init__.py` → `_trigger_deepseek_deadend_review()`

**触发信号**（任一即触发，由`_check_deadend_pattern()`检测）：
- 同一文件连续被修改3次（修补模式）
- 同一错误连续出现2次（方向性错误）
- 最近5次工具调用都是修补性质（patch/terminal修bug）
- MCP/SDK调用失败后重试超过1次（应立即降级而非重试）
- 同一技术方向尝试超过2次仍未解决

**触发后流程**：
1. 收集当前失败记录（最近5次工具调用的参数和结果）
2. 用**对抗头脑风暴模式**（`--mode brainstorm-attack`）调DeepSeek
3. Prompt模板：
   ```
   当前任务：[任务描述]
   当前方案：[正在使用的技术路径]
   失败记录：[最近N次失败的详细信息]
   请挑战当前方案的假设，提出至少2个根本不同的替代方案。
   ```
4. DeepSeek返回替代方案后，评估并选择新方向
5. 如果DeepSeek也确认当前方案可行（只是实现细节问题），则降低重试次数限制为1次

**与鲁班死胡同防御协议的关系**：本节是鲁班SKILL.md中"死胡同防御协议"的方案3（DeepSeek自动论证）的具体实现规范。

## 支持文件

- `scripts/ds_review_runner.py` — 5模式runner脚本，支持--mode/--model/--effort/--hermes-file参数
- `references/skill-evolution-v3-review.md` — v3进化4轮安全审查完整记录
- `references/skill-evolution-v2-review.md` — v2进化方案审查记录（3Critical+4Medium）
- `references/deepseek-thinking-mode-benchmarks.md` — 思考模式性能测试
- `references/deepseek-v2-mode-benchmarks.md` — 5模式性能测试
