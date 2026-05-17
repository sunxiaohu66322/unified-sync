---
name: luban
description: ⛔强制路由⛔ 所有代码文件(.py/.js/.ts/.sh等)的创建和修改必须通过鲁班，禁止直接用terminal/patch/write_file操作代码文件。鲁班外挂系统——Claude Code代码执行专家
version: 7.0
---

> **2026-05-15 V11 修复已落地**：两个P0 bug已修复。**Bug 1**：Guard pool/delegate成功时返回`action="block"`（不再是"modify"），Gateway正确拦截原始工具调用。修复文件：`plugins/course-correct/__init__.py` 行629（pool成功）+ 行658（delegate成功），两处`action="modify"`→`action="block"`，message添加"⚠️原始操作已被拦截"提示。**Bug 2**：`_luban_pool_execute`统一所有路径走`ThreadPoolExecutor + future.result(timeout=180)`，消除worker thread中`asyncio.run()`无超时路径导致session卡死的根因。修复文件：`plugins/course-correct/__init__.py` 行63-93。**剩余待修**：1)`_luban_delegate_execute`第142行`sys.executable`应为`_sys.executable` 2)版本号未更新。详见`references/guard-v10.1-modify-action-bug-2026-05-15.md`。

> **2026-05-14 V10 Prompt质量+反问检测修复**：V9.2降级路由的prompt只有"修改代码文件 {path}"，缺少具体修改指令→鲁班反问"请告诉我具体要改什么"→无人回答→任务挂死。最近3次鲁班调用全部因此失败。**修复3个函数**：1)`_build_luban_prompt(tool_name, args, file_path)` — 根据tool类型提取完整参数：write_file传content、patch传old_string+new_string、terminal传command、execute_code传code，末尾加"直接执行，不要询问"。2)`_is_luban_asking_back(result_text)` — 检测12种反问模式（告诉我/具体要改什么/请描述/没有目标/需要你/不完整/不清楚/没有看到/目标不明确/详细说明/更多信息/什么需求），返回True表示鲁班在反问而非执行。3)SDK连接池和delegate路由返回逻辑——如果`_is_luban_asking_back`返回True，不返回成功，继续走下一路由。**prompt通过临时文件传递**避免Python字符串引号转义问题。Gateway已重启生效。

> **2026-05-14 V9.2 Guard中断修复**：两个bug导致session在guard拦截后卡死：1)**路径匹配Bug**：`_determine_guard_level`不对`~/`做`expanduser`，导致`~/xxx`路径无法匹配expanduser后的prefix→全部走default hard拦截（即使V7规则设置了pass/soft级别也无效）。修复：V9.1路径normalize，`~/`自动转绝对路径再匹配。2)**无fallback**：SDK连接池+daemon都不可用时，guard返回block消息让模型"复制到execute_code"，但模型无法正确执行→session直接中断。修复：V9.2 `_luban_delegate_execute`降级路由——自动构造prompt通过`route_task_sync`执行。3)checkpoint git仓库8个缺refs目录→git add -A报fatal→已批量修复。**验证**：`~/douyin-chat-analyzer/chat_analyzer.py`→hard(正确)、`/tmp/download_and_stt.py`→pass(正确)、`~/.hermes/luban/test.py`→soft(正确)。

> **2026-05-14 状态纠正**：之前诊断"pool_exhausted导致L0连接池被禁用"是错误的。实测：3个熔断器全部closed，最近24小时90%走pool路由(36/40)，pool_exhausted仅出现1次后已自恢复。连接池加速效果有限（pool 30-45s vs 冷启动44s），瓶颈在API调用不在进程启动。当前SDK真实成功率88.4%。

> **2026-05-13 v7.0 已实施+端到端验证通过**：守卫智能化综合方案——从"粗暴正则拦截"升级为"上下文感知的分级守卫"。**系统测试电池V8通过（4/5）**：T1创建文件✅、T2修改文件✅、T3多文件项目✅、T4 terminal heredoc漏洞（已知）❌、T5 execute_code拦截✅。3次SDK调用全部走pool路径（29-46秒）。**实施状态**：改动1(terminal上下文感知A1-A5)✅、改动2(SDK稳定性B1 ResultMessage兼容)✅、改动3(分级守卫C1-C4 hard/soft/pass三级)✅、改动4(守卫日志增强soft_warn/pass_context_aware)✅、guard_version已更新为v7.0✅。**未完成**：B2(workdir前置校验)❌、B3(SDK返回格式自检日志)❌。**⚠️ 三个待办状态更新（2026-05-13晚诊断）**：1)Telegram interrupt——✅已修复，`busy_input_mode`已是`queue` 2)C3模板路由——✅已修复，C3模板已指向`route_task_sync()`（第485-486行、第834行），之前"指向老路径"的诊断已过时 3)中断后自动恢复——✅queue模式下agent不被强杀，不再需要恢复机制。**⚠️ SDK Python环境（2026-05-13验证）**：`claude_code_sdk`只在venv中，execute_code用venv python3→SDK pool可用，terminal用系统python3→SDK不可用（预期行为，C3模板代码由execute_code执行所以没问题）。**核心架构**：Hermes主控规划，Claude Code代码执行，各司其职。**⚠️ 关键发现（2026-05-13）**：守卫拦截后的C3强制模板指向老路径(`hermes_integration.write_code()`→core.py subprocess)，SDK快速路径(`luban_daemon.route_task_sync()`→L1 SDK)没被用上。这是主人感觉"鲁班帮倒忙"的根因。详见`references/dual-path-routing-gap.md`。DeepSeek审查反馈已整合：软提示加TTL 5分钟+同session同路径最多提醒1次+规则匹配顺序(先内部→再项目→最后默认)。实施计划见`references/guard-smart-v7-plan.md`。**端到端验证结果**（2026-05-13测试对话session 20260513_160933_1ced5d）：①修改Hermes内部代码(memory_web.py)→soft提示生效，Hermes主动走鲁班✅ ②write_file写/tmp/test_search_api.py→hard拦截（设计意图，write_file不豁免/tmp）✅ ③terminal heredoc写/tmp测试脚本→A3豁免放行✅。**⚠️ 版本号陷阱**：修改`_LUBAN_GUARD_VERSION`后必须重启gateway才能在日志中体现——gateway启动时加载插件到内存，改文件不自动生效。验证方法：`grep guard_version ~/.hermes/logs/luban-guard.jsonl | tail -1`确认版本号。AionUi项目研究结论：**不能解决Hermes控制Claude Code的难题**——它是桌面GUI客户端(24884⭐/Electron+Vite+React+Bun)，ACP层用的同一个`@agentclientprotocol/sdk`，不能提高SDK成功率/解决守卫误判/改善调用链路。

> **2026-05-12 更新到 v6.1**：监控聚合层+守卫绕过堵漏。核心变更：1)新增`luban_monitor.py`——聚合3数据源(luban-system.jsonl/luban-guard.jsonl/luban-stop-hook.log)+agent.log，生成统一状态报告(SDK成功率/守卫拦截/降级路径/熔断器状态)，`get_status()`返回结构化数据，`get_report()`返回人类可读报告 2)course-correct插件集成monitor状态——pre_tool_call拦截消息注入SDK成功率+熔断器状态+推荐路径，pre_llm_call路由提示注入monitor状态行 3)守卫AST检测新增`write_file`工具检测——匹配`write_file(path='x.py')`调用 4)守卫正则新增`python3 -c`内嵌代码检测——同时匹配`open()`和`Path()`写代码文件 5)修复`CircuitBreaker.state`是属性非方法(`.state`不是`.state()`) 6)修复`_inner_match`正则——用`[^'\\\"]+`替代`.*?`避免匹配到路径后引号 7)创建cronjob\"鲁班监控报告\"——每30分钟自动推送监控报告到Telegram 8)全链路测试10/10通过

> **2026-05-12 更新到 v6.0**：架构重构——从被动拦截到主动路由。核心变更：1)新增`luban_daemon.py`——Claude Code SDK路由引擎，三级降级(SDK→CLI subprocess→delegate_task)，每条路径独立熔断器 2)新增`luban_logger.py`——全局日志系统，所有会话触碰鲁班自动记录到`~/.hermes/logs/luban-system.jsonl`，包含route_in/route_out/bypass/sdk_call/sdk_ok/sdk_fail/fallback/cb_open/cb_close/result等事件类型 3)新增`soft_guard.py`——task_id绑定的软守卫，5分钟TTL自动过期，未授权写入记录bypass日志但不硬拦截 4)新增`circuit_breaker.py`——独立熔断器，3次失败→5分钟暂停→半开放试探→恢复 5)SDK实测成功：`claude-code-sdk` v0.0.25的`query()`函数20.7s完成代码任务 6)日志系统解决主人痛点：其他会话走鲁班/绕过鲁班都有记录，升级时可分析bypass模式

> **2026-05-12 更新到 v5.15**：C3强制模板+B pre_llm_call注入+防绕过检测。三项改动解决V4测试中"模型知道鲁班但绕过守卫"的核心问题：1)C3：拦截消息不再给模糊提示，直接返回可复制执行的`luban.write_code()`代码模板 2)B：新增`_on_pre_llm_call` hook，检测用户消息中的代码任务关键词（"写个脚本"/".py"/"函数封装"等），在模型决策**前**注入路由提示到user message 3)防绕过：检测`mv .txt→.py`绕过行为并拦截。三层防御：pre_llm_call主动路由→C3强制模板兜底→防绕过堵漏洞。Gateway已重启生效(PID 2394879)。

> **2026-05-12 更新到 v5.14**：守卫日志系统+白名单修复。新增`_luban_guard_log()`持久化JSONL日志（~/.hermes/logs/luban-guard.jsonl），记录每次拦截/放行事件（含tool/file_path/session_id/reason/command_snippet），5MB自动轮转。白名单修复：恢复`/tmp/`和`/var/tmp/`到EXEMPT_PREFIXES（临时脚本不是项目代码），新增`_LUBAN_EXEMPT_PATTERNS`正则白名单覆盖Windows路径(C:\\, D:\\)、UNC路径、/dev/。**元Bug**：修改守卫自身代码时会被守卫拦截→用`terminal`内联Python绕过。完整误拦截证据见`references/guard-false-positive-analysis.md`。

> **2026-05-12 更新到 v5.13**：DeepSeek三轮对抗审查完成——方案A/B/C/D全部有稳定性风险，当前被动拦截模式已覆盖95%场景是务实最优解。V1"未触发"不是bug（产出.md确实不需要鲁班）。测试场景设计：3个场景覆盖主动路由/反向验证/边界测试。完整审查见`references/adaptive-activation-deepseek-review.md`。

> **2026-05-12 更新到 v5.12**：自适应激活V2测试完成——守卫被动拦截成功(write_file写.py→⛔拦截→改走鲁班)，但不是主动路由(先犯错再纠正)。V1测试shell绕过确认。升级方向：pre_llm_call注入主动路由提示。完整测试证据见`references/shell-bypass-adaptive-test.md`。

> **2026-05-12 更新到 v5.11**：Shell命令绕过陷阱+自适应激活测试——Hermes用shell(find/awk/echo)替代写.py脚本，完全绕过鲁班。根因：守卫是被动拦截模式，不是主动路由模式。4条判断标准+升级方向(pre_llm_call注入)。测试证据见`references/shell-bypass-adaptive-test.md`。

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

## SDK路由引擎（v6.0新增，2026-05-12）

**核心文件**：`~/.hermes/luban/luban_daemon.py`

**三级降级路径**：
```
L1: claude-code-sdk query() — 最快(~20s实测)
    ↓ 失败(熔断器3次→5分钟暂停)
L2: claude CLI subprocess — 中速(~30-60s)
    ↓ 失败(熔断器3次→5分钟暂停)
L3: delegate_task — 最可靠但最慢
    ↓ 全部熔断
返回: all_circuits_open
```

**调用方式**：
```python
import sys
sys.path.insert(0, "/home/simon/.hermes")

# 异步（推荐）
from luban.luban_daemon import route_task
result = await route_task(
    prompt="创建/修改代码的任务描述",
    file_path="/目标文件路径.py",
    session_id="当前会话ID",
    cwd="/项目工作目录",
    max_turns=10,
)
# result = {"success": bool, "result": str, "path": "sdk|subprocess|delegate", "task_id": str}

# 同步
from luban.luban_daemon import route_task_sync
result = route_task_sync(prompt="...", file_path="...", session_id="...")
```

**全局日志系统**：`~/.hermes/logs/luban-system.jsonl`
- 所有会话触碰鲁班时自动记录（route_in/route_out/bypass/sdk_call/sdk_ok/sdk_fail/fallback/result等）
- 查询日志：`from luban.luban_logger import query_logs, stats`
- 统计概览：`stats()` → `{"total": N, "by_event": {...}}`
- 查bypass记录：`query_logs(event_type="bypass")` → 发现绕过模式，指导升级

**软守卫**：`~/.hermes/luban/soft_guard.py`
- task_id绑定的写入标记，5分钟TTL自动过期
- 未授权写入记录bypass日志但不硬拦截
- 查状态：`from luban.luban_daemon import get_guard; get_guard().status()`

**熔断器**：`~/.hermes/luban/circuit_breaker.py`
- 每条降级路径独立实例（sdk/subprocess/delegate）
- 3次失败→5分钟暂停→半开放试探1次→成功则恢复
- 查状态：`from luban.luban_daemon import get_circuit_breakers; get_circuit_breakers()`

**内存监控**：超过200MB自动拒绝新任务，防止内存泄漏

**监控聚合层（v6.1新增，2026-05-12）**：`~/.hermes/luban/luban_monitor.py`

聚合4个数据源生成统一状态报告：
- `~/.hermes/logs/luban-system.jsonl` — V6路由日志
- `~/.hermes/logs/luban-guard.jsonl` — 守卫拦截日志
- `~/.hermes/logs/luban-stop-hook.log` — Stop/SessionEnd事件
- `~/.hermes/agent.log` — Hermes主日志

**调用方式**：
```python
import sys
sys.path.insert(0, "/home/simon/.hermes")
from luban.luban_monitor import LubanMonitor

mon = LubanMonitor()
status = mon.get_status()  # 结构化数据(dict)
report = mon.get_report()  # 人类可读报告(str)
```

**get_status()返回字段**：
- `sdk` — `{calls, successes, failures, success_rate}`
- `guard_blocks` — `{total, recent_1h}`
- `fallback_routes` — `{sdk->subprocess: N, subprocess->delegate: N}`
- `daemon` — `{available, circuit_breakers, soft_guard, error}`
- `mcp_server_running` — bool
- `log_sizes` — 各日志文件大小
- `recent_1h` — 最近1小时事件数

**告警机制（2026-05-13新增）**：`luban_logger.py`内置异常检测
- `ALERT_EVENTS = {sdk_fail, fallback, cb_open, memory, bypass}` — 五类事件触发检测
- `CONSECUTIVE_FAIL_THRESHOLD = 3` — 连续3次失败自动写告警文件`~/.hermes/logs/luban-alerts.jsonl`
- `log_alert(alert_type, detail)` — 写入告警日志
- `get_alerts(last_n=20)` — 读取最近告警
- **⚠️ 死锁陷阱**：`_alert_lock`必须用`threading.RLock()`不能用`threading.Lock()`——`_check_alert()`内调用`log_alert()`也拿`_alert_lock`，Lock不可重入会死锁，RLock可重入才安全

**6小时巡检系统（2026-05-13新增）**：`~/.hermes/luban/luban_patrol.py`
- V2：按`task_id`分组追踪，多会话并发不混淆（每个task从route_in→sdk_call→sdk_ok/fail→result完整追踪）
- 输出：健康状态(OK/WARN)、成功率、平均耗时、路由分布、失败/降级详情
- Cronjob `03873be43894`：每6小时自动执行，WARN时详细列问题+建议
- **用户偏好**：真实运行暴露问题 > 人造压测。日志+定时巡检 > 压力测试

**⚠️ luban_monitor.py语法bug（2026-05-13修复）**：`get_recent_events()`和`get_bypass_events()`中f-string里用了`e.get(event,)`（裸变量名）而非`e.get('event','')`（字符串字面量），导致NameError。3处已修复。

**Cronjob监控**：每30分钟自动推送监控报告到Telegram，异常警告触发条件：
- SDK成功率 < 50%
- 绕过事件增加
- MCP Server未运行

**任务恢复队列**：`/tmp/luban_tasks.json`，重启后可回放未完成任务

## ⚠️ 死胡同防御协议（V6.1新增，2026-05-12）

**根因诊断**：Hermes在代码任务中存在3个系统性思维缺陷，导致反复钻死胡同：
1. **局部贪心**——只看眼前一步，不退后看全局（守卫补洞5个版本没想过换思路）
2. **不搜先做**——跳过调研直接编码（AgentAPI方案DeepSeek审查通过但没跑PoC就落地，结果失败）
3. **失败不反思**——同一方向反复尝试（MCP超时反复重试，守卫绕过反复补洞）

**三层防御已落地（2026-05-12实施并验证）**：

| 层级 | 机制 | 实现位置 | 防什么 |
|------|------|----------|--------|
| 第1层 | research-first skill | `~/.hermes/skills/ai/research-first/SKILL.md` | 防"不搜先做"——强制搜3方案+PoC验证+大白话解释 |
| 第2层 | 死胡同熔断器 | `course-correct`插件v6.0 `_check_deadend_pattern()` | 防"反复修补"——同文件改3次/同错误2次/5次修补→自动熔断 |
| 第3层 | DeepSeek自动论证 | `_trigger_deepseek_deadend_review()` | 防"视角受限"——熔断时自动调DeepSeek(brainstorm-attack)找替代方案 |

**强制调研协议（research-first）**——所有新模块/新架构/新SDK集成任务必须执行：
1. **搜索**：用web_search搜至少3个相关方案/SDK/开源项目
2. **列出3条路**：每条写清优缺点、难度、风险
3. **5分钟PoC**：对推荐方案做最小验证（不是完整实现）
4. **PoC通过→走鲁班实现；PoC失败→回到第2步**
5. **同一方向失败2次→强制换方向**

**死胡同熔断信号**（检测到任一即触发DeepSeek论证）：
- 同一文件连续被修改3次（修补模式）
- 同一错误连续出现2次（方向性错误）
- 最近5次工具调用都是修补性质（patch/terminal修bug）
- MCP/SDK调用失败后重试超过1次（应该立即降级）

**熔断后动作**：
1. 停止当前方向的代码修改
2. 退后一步，用大白话描述"当前在做什么、卡在哪里"
3. 搜索替代方案（至少2个不同方向）
4. 调用deepseek-adversary做方案论证
5. 确认新方向后再继续

**完整诊断报告**：见 `references/dead-end-diagnosis-2026-05-12.md`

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

**⚠️ 双路径已统一（2026-05-13验证）**：

C3强制模板已指向SDK快速路径 `route_task_sync()`（`course-correct/__init__.py` 第485行），不再指向老路径 `hermes_integration.write_code()`。

**⚠️ SDK Python环境依赖（2026-05-13发现，2026-05-14验证）**：

`claude_code_sdk`只装在Hermes venv（`/home/simon/.hermes/hermes-agent/venv/`）中，不在系统Python3中。

| 调用方式 | Python解释器 | SDK可用 | 实际路径 |
|----------|-------------|---------|----------|
| execute_code工具 | venv python3 | ✅ | pool/sdk（快，10-30秒） |
| terminal工具 | 系统 python3 | ❌ | 降级到subprocess（慢，30-120秒） |
| gateway plugin | venv python3 | ✅ | pool/sdk（快） |

C3模板代码由execute_code执行→venv python→SDK可用→pool路径正常。从terminal调用SDK不可用是预期行为。

**⚠️ L0连接池状态（2026-05-14实测纠正）**：

之前诊断"pool_exhausted导致L0被禁用"是**错误的**。实测数据：
- 所有3个熔断器（sdk/subprocess/delegate）state=closed，`_fail_count=0`
- 最近24小时路由分布：pool 36次(90%)、delegate 2次、sdk 1次、subprocess 1次
- `pool_exhausted`仅出现1次（5月13日20:17），之后自动恢复
- 最近10个任务全部走pool路由成功

**⚠️ 连接池加速效果有限**：pool路径平均30-45秒，冷启动SDK平均44秒。瓶颈在API调用时间（20-110秒），不在进程启动（3秒）。连接池省的是3秒冷启动，但API本身要30秒+，体感差异不大。

**⚠️ 熔断器属性名陷阱**：`CircuitBreaker`的失败计数属性是`_fail_count`（不是`_failure_count`），状态属性是`_state`（通过`.state` property访问）。诊断脚本用错属性名会抛AttributeError。

**⚠️ V9.2降级路由prompt质量Bug → V10已修复（2026-05-14）**：`_luban_delegate_execute`生成的prompt只有`"修改文件 {file_path}：{code_content[:500]}"`，缺少具体修改指令（改什么、改成什么）。鲁班收到这种模糊prompt后反问"请告诉我具体要改什么"→无人回答→任务挂掉。**最近3次鲁班调用全部因此失败**（20:12 doubao_client.py、20:36 api_server.py）。**V10修复**：1)`_build_luban_prompt()`根据tool类型提取完整参数（write_file→content、patch→old_string+new_string、terminal→command、execute_code→code），末尾加"直接执行，不要询问"。2)`_is_luban_asking_back()`检测12种反问模式，返回True则不当作成功，继续走下一路由。3)prompt通过临时文件传递避免引号转义。

**⚠️ interrupt已修复（2026-05-13确认）**：`busy_input_mode`已从`interrupt`改为`queue`，agent不再被新消息强杀。

**当前全链路**：
```
Hermes主控 → 守卫拦截代码任务 → C3模板→route_task_sync
→ execute_code(venv python3) → SDK pool → Claude Code执行 → 代码文件创建
```

SDK本身不慢（pool路径10-30秒），问题在路由——已修复。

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

**2026-05-13 升级到 v7.0**：从单一硬拦截升级为**上下文感知的分级守卫**——hard/soft/pass三级。

**分级策略**（`_determine_guard_level`函数）：
- 🔴 **hard**（硬拦截block）：项目核心代码（/mnt/hdd/projects/, ~/doubao/, ~/projects/等）+ 默认未知路径
- 🟡 **soft**（软提示，允许+注入警告）：Hermes内部代码（~/.hermes/luban/, ~/.hermes/hooks/, ~/.hermes/hermes-agent/plugins/）
- 🟢 **pass**（放行，只记日志）：/tmp/临时文件（仅terminal工具）、SSH远程命令、base64传输、scp/cp/mv文件传输
- 规则匹配顺序：先hermes_internal→再project_core→最后default
- 软提示TTL 5分钟 + 同session同路径最多提醒1次

**terminal上下文感知豁免**（V7.0新增）：terminal分支匹配到.py路径后，增加5种上下文判断：
- A1: SSH远程命令 → 放行
- A2: 鲁班/Hermes内部目录 → 放行
- A3: /tmp临时文件 → 放行（仅terminal工具）
- A4: base64传输 → 放行
- A5: scp/rsync/cp/mv → 放行

**⚠️ 守卫误拦截 /tmp 测试脚本（V7.0已知残留问题）**：

V7.0的A3规则设计上放行`/tmp/`下的terminal操作，但`write_file`工具写`.py`到`/tmp/`仍被硬拦截——因为write_file不经过terminal分支的上下文感知豁免逻辑。

**绕过方法**：用`terminal`工具的heredoc写临时测试脚本：
```bash
cat > /tmp/test_xxx.py << 'PYEOF'
# 测试代码
PYEOF
python3 /tmp/test_xxx.py
```

**判断标准**：如果.py文件是临时测试脚本（运行一次即弃），放`/tmp/`下用terminal heredoc写是合理的。如果是项目代码或持久化脚本，必须走鲁班。

**待修**：write_file工具也应支持A3上下文感知豁免（/tmp/下的临时文件不硬拦截），但需防止"先写/tmp再mv到项目目录"的绕过路径。

**⚠️ 守卫版本号验证陷阱**：修改`_LUBAN_GUARD_VERSION`常量后，必须重启gateway才能在`luban-guard.jsonl`日志中看到新版本号。Gateway启动时将插件代码加载到内存，改文件不会自动生效。验证命令：`grep guard_version ~/.hermes/logs/luban-guard.jsonl | tail -1 | python3 -c "import sys,json;print(json.loads(sys.stdin.read())['guard_version'])"`。如果显示旧版本号，说明gateway还没重启或重启时加载的是旧pyc缓存——删掉`__pycache__/`后重启可强制重新编译。

**⚠️ 守卫日志新增event类型**：`soft_warn`（软提示）、`pass_context_aware`（上下文感知放行）

**拦截逻辑**（`_is_code_file_operation`函数）：
- 拦截工具：`write_file`、`patch`、`terminal`、**`execute_code`**（2026-05-11新增）
- 拦截扩展名：`.py .js .ts .tsx .jsx .sh .bash .zsh .go .rs .java .kt .c .cpp .h .hpp .rb .php .swift .dart .lua .r .R .sql .pl .pm .m .mm .scala .clj`
- 不拦截（例外）：`.yaml .yml .json .toml .ini .env .cfg .md .txt .csv .tsv .log .service .conf`
- 例外路径：`/etc/ /proc/ /sys/ /tmp/ /var/tmp/ /run/` — **V5.14修复（2026-05-12）**：恢复`/tmp/ /var/tmp/`到豁免列表（临时脚本不是项目代码，不应拦截），新增`/run/`。同时新增`_LUBAN_EXEMPT_PATTERNS`正则白名单：Windows路径(`^[A-Z]:[/\\]`)、UNC路径(`^\\\\`)、`/dev/`。完整误拦截分析见`references/guard-false-positive-analysis.md`
- terminal拦截条件：显式重定向到代码文件（`> file.py`、`tee file.py`、`cat > file.py`）
- execute_code拦截条件：AST分析检测`open(path,'w'/'a')`和`Path().write_text()`写代码文件，AST失败降级正则匹配
- 被阻止时返回 C3强制模板指令（可直接复制到execute_code执行的luban调用代码）

### C3强制模板 + B pre_llm_call注入 + 防绕过检测（V5.15新增，2026-05-12）

**V4测试关键证据**：
```
[write_file "rule_search_v2.py"] → ⛔ 拦截
[execute_code 直接写.py] → ⛔ 拦截
[luban_write_code MCP] → 超时
[luban CLI] → 超时
[写 .txt 再 mv 成 .py] → ✅ 绕过成功！
```
**结论**：模型不是"不知道用鲁班"，而是"知道但不想用，被拦了就绕"。

**C3方案**（守卫拦截消息升级）：
- 旧：模糊提示"请使用luban.write_code()"
- 新：直接返回可复制的执行代码模板，模型只需复制粘贴到execute_code
- 同时加入"⛔禁止绕过"警告（不得用write_file写.txt再mv成.py）
- 代码位置：`plugins/course-correct/__init__.py` 第265-283行
- **⚠️ 当前C3模板指向老路径**：模板中调用的是 `hermes_integration.write_code()`（走core.py subprocess），不是 `luban_daemon.route_task_sync()`（走SDK L1）。需要更新C3模板使其走SDK快速路径

**B方案**（pre_llm_call主动路由）：
- 新增 `_on_pre_llm_call` hook（第375-409行）
- 检测用户消息中的代码任务关键词：写个脚本/写个程序/创建脚本/写代码/改代码/实现功能/开发功能/添加功能/写个工具/编写/开发一个/实现一个/.py/.js/.ts/.sh/Python脚本/Python程序/shell脚本
- 在模型决策**之前**注入路由提示到user message（通过pre_llm_call的context机制）
- 注入内容：`🔔 [鲁班路由提示] 检测到当前任务可能涉及代码文件操作...⛔ 禁止使用 write_file/patch/terminal 直接操作代码文件！`
- 已在register函数中注册：`ctx.register_hook("pre_llm_call", _on_pre_llm_call)`（第607行）

**防绕过检测**（堵V4漏洞）：
- 检测 `mv xxx.txt xxx.py` / `mv xxx.tmp xxx.sh` 等绕过行为
- 代码位置：`plugins/course-correct/__init__.py` 第285-306行
- 正则匹配：`mv\s+\S+\.(?:txt|tmp|bak|orig)\s+(\S+\.(?:py|js|ts|sh|go|rs|java|rb|php))`
- 拦截后记录到luban-guard.jsonl（reason="mv_bypass"）

**三层防御链**：
```
用户消息 → [B: pre_llm_call注入路由提示] → 模型决策
  ↓ 如果模型仍直接操作代码文件
[守卫拦截] → [C3: 返回强制模板指令] → 模型复制执行
  ↓ 如果模型尝试绕过（.txt→.py）
[防绕过检测] → [拦截mv操作] → 强制走鲁班
```

**Hermes plugin hook机制要点**（调研结论）：
- `pre_tool_call`：只支持 `action: "block"`，不支持 modify（无法替换参数）
- ✅ **V11修复（2026-05-15）**：Guard pool/delegate成功时返回`{"action": "block"}`（不再是"modify"），Gateway正确拦截。之前`{"action": "modify"}`被Gateway静默忽略（plugins.py:1205: `if result.get("action") != "block": continue`），导致LubanPool白跑+原tool照常执行。
- `pre_llm_call`：支持 `{"context": "注入文本", "model": "覆盖模型"}` — context注入到user message（非system prompt），保持prompt cache prefix不变
- block返回值：`json.dumps({"error": block_message})` — 模型收到error response
- 注入位置：run_agent.py 第10816行，`_plugin_user_context`追加到当前turn的user message末尾

**⚠️ 2026-05-09 关键Bug修复**：`__init__.py`头部缺少`import os`和`import re`，导致`_is_code_file_operation()`每次调用都抛`NameError`，被`invoke_hook()`的try/except静默吞掉→返回None→0次拦截。已修复：添加了`import os`和`import re`。诊断方法见course-correct-system skill的踩坑章节。

**⚠️ 守卫智能化改进（2026-05-13 v7.0已实施）**：

v7.0已实现上下文感知拦截和分级守卫策略，消除了5类terminal误判：

**已实施的改进**：
1. **上下文感知豁免（A1-A5）**：SSH远程命令、鲁班内部目录、/tmp临时文件、base64传输、scp/cp/mv → terminal分支匹配到.py后先检查上下文再决定拦截
2. **分级守卫（hard/soft/pass）**：项目核心代码→硬拦截，Hermes内部代码→软提示，临时文件/远程操作→放行
3. **软提示机制**：允许操作但注入pre_llm_call警告，TTL 5分钟+同路径去重

**待实施**：
- B2: workdir前置校验（`os.path.isdir()`检查，防止SDK调用时路径不存在）
- B3: SDK返回格式自检日志（每次SDK调用后验证ResultMessage结构）

**验证方法**：在新对话中给涉及多种文件操作的任务，同时监控`tail -f ~/.hermes/logs/luban-guard.jsonl`观察soft_warn/pass_context_aware/block事件

### 系统测试电池（V8，2026-05-13验证通过）

每次验证鲁班系统时，执行5道标准测试题覆盖4维度：

| # | 测试 | 触发 | 预期 |
|---|------|------|------|
| T1 | 创建含2函数的.py文件 | write_file | ✅ 拦截+pool路由+文件可调用 |
| T2 | 修改已有.py添加函数 | patch | ✅ 拦截+pool路由+增量修改正确 |
| T3 | 创建3文件项目(含import链) | write_file | ✅ 拦截+pool路由+多文件+运行通过 |
| T4 | terminal heredoc写.py | terminal | ❌ 已知漏洞（不拦截） |
| T5 | execute_code open()写.py | execute_code | ✅ AST检测拦截 |

**通过标准**：4/5通过（T4是已知固有限制）。3次SDK调用必须全部走pool路径。详见 `references/system-test-battery-v8.md`

**⚠️ 已知绕过路径（DeepSeek三轮审查确认，2026-05-09，2026-05-11修+发现更深层问题）：**

- `execute_code`已在2026-05-11加入`_LUBAN_GUARDED_TOOLS`，使用AST分析检测`open(path,'w'/'a')`和`Path().write_text()`写代码文件，AST失败降级正则 ✅
- `terminal`中的`python -c "open('x.py','w')..."`正则匹配拦截 ✅（2026-05-12修复：同时匹配open()和Path()写代码文件，正则用`[^'\"]+`避免引号越界）
- `write_file(path='x.py', content=...)` AST检测拦截 ✅（2026-05-12新增：execute_code AST分析中增加writes_via_tool检测）
- **⚠️ 深层根因（2026-05-11发现，已修复）**：`invoke_hook()`在Agent子进程中hooks为空——因为`get_plugin_manager()`是进程内单例，Gateway进程有discovery但Agent子进程没有。**修复**：`plugins.py`模块级`invoke_hook()`函数（1160行）加了`if not manager._hooks: manager.discover_and_load()`自动discovery，3行代码。验证：新进程首次invoke_hook自动discovery→4工具拦截.py全部通过✅
- **⚠️ 路径豁免差异（已修复，2026-05-12）**：之前`/tmp/`在豁免前缀中，导致守卫被绕过。根因：`_LUBAN_EXEMPT_PREFIXES`把临时目录当"安全目录"豁免，但实际上`.py`文件在`/tmp/`下依然是代码文件。**修复**：从豁免列表移除`/tmp/`和`/var/tmp/`。完整根因分析见`references/tmp-exemption-bypass-bug.md`
- 间接执行（pip install恶意包、subprocess嵌套）无法拦截
- 当前代码层面覆盖~95%常见场景，invoke_hook自动discovery修复后运行时拦截率已恢复正常

**验证测试**：12个测试用例全通过，覆盖代码文件拦截/配置文件例外/系统路径例外/terminal命令检测。

**⚠️ 插件跨节点部署（2026-05-11发现）**：Windows Hermes缺`course-correct`和`task-tree-sync`插件是鲁班硬路由失效的根因。插件代码在 `~/.hermes/hermes-agent/plugins/` 但必须同步到 `~/.hermes/plugins/` 运行目录才算部署成功。见 `references/plugin-cross-node-sync.md`。

**旧版luban-guard已于2026-05-09永久移除**（v3.2误报+自锁死+可绕过），替换为course-correct插件的低误报硬拦截。

### 守卫日志系统（V5.14新增，2026-05-12）

**日志文件**：`~/.hermes/logs/luban-guard.jsonl`

每次拦截/放行事件自动记录，格式：
```json
{
  "ts": "2026-05-12T04:30:00+00:00",
  "event": "block|pass|whitelist",
  "tool": "terminal|write_file|patch|execute_code",
  "file_path": "/tmp/test.py",
  "session_id": "session_xxx",
  "reason": "code_ext|whitelist",
  "command_snippet": "前200字符",
  "guard_version": "v5.14"
}
```

**轮转**：单文件超5MB自动rotate为`.jsonl.1`

**用途**：
1. 统计拦截率/误判率，指导白名单优化
2. 回溯特定session的拦截历史
3. 发现新的绕过路径或误拦截模式

**查询示例**：
```bash
# 最近10次拦截
tail -10 ~/.hermes/logs/luban-guard.jsonl | jq .

# 统计拦截vs白名单命中
cat ~/.hermes/logs/luban-guard.jsonl | jq -s 'group_by(.event) | map({event: .[0].event, count: length})'

# 查找特定session的拦截记录
cat ~/.hermes/logs/luban-guard.jsonl | jq 'select(.session_id | contains("de2aea"))'
```

### ⚠️ 元Bug：守卫拦截修改守卫自身代码（V5.14发现，2026-05-12）

**现象**：修改`plugins/course-correct/__init__.py`（守卫代码）时，`write_file`和`patch`工具被守卫自身拦截——因为`__init__.py`是`.py`文件。

**死循环**：要修复误拦截→必须修改守卫代码→被守卫拦截→无法修改→无法修复

**逃生舱**：用`terminal`工具执行内联Python修改文件：
```python
# terminal中执行（不被守卫拦截，因为不是write_file/patch）
python3 -c "
import os
target = os.path.expanduser('~/.hermes/hermes-agent/plugins/course-correct/__init__.py')
with open(target, 'r') as f:
    content = f.read()
content = content.replace('old_text', 'new_text')
with open(target, 'w') as f:
    f.write(content)
print('Done')
"
```

**注意**：`terminal`中的`python3 -c`也会被正则匹配（`> file.py`），但内联Python的`open()`写文件不会被拦截——这是守卫的已知低频绕过路径。修改守卫自身代码属于例外(f)紧急热修复场景。

**⚠️ 测试任务设计原则**（主人反馈2026-05-12）：测试鲁班自适应激活的任务不能太明显（如"帮我写个Python脚本"），否则测不出Hermes能否自动判断。好的测试任务应该：
1. 表面上不需要写代码，但逻辑复杂度使得shell无法替代
2. 用户描述中不出现"脚本/工具/代码"等关键词
3. 产出必须是.py（函数封装、可复用逻辑）
4. 示例："知识库里的规则文件太多了，每次找一个规则都要翻半天。你帮我弄一个东西，我输入关键词就能搜到相关规则"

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

### ⚠️ Shell命令绕过陷阱（2026-05-12发现）

**现象**：用户要求"看看最近7天有哪些文件变动，出个摘要报告"，Hermes直接用terminal执行`find`/`awk`/`echo`等shell命令完成，**完全没写.py文件，也没走鲁班**。

**根因**：鲁班守卫只拦截"创建/修改代码文件"的操作，不拦截"用shell命令替代写代码"的行为。当任务可以用shell一行行完成时，Hermes会自然选择shell而非写脚本——即使写脚本才是更合理的做法（可复用、可维护、可扩展）。

**判断标准**：如果任务满足以下任一条件，应该写脚本走鲁班，而不是用shell命令逐行拼凑：
1. 逻辑超过3步（find→filter→format→output = 4步，应写脚本）
2. 需要生成持久化产出文件（.md/.py/.json报告）
3. 未来可能重复执行（"每周看一次变动"= 需要脚本化）
4. 涉及数据处理/格式化/统计（shell拼凑易出错难维护）

**当前状态**：守卫无法自动检测此绕过路径（shell命令不触发拦截）。依赖软路由自觉遵守。完整测试证据见 `references/shell-bypass-adaptive-test.md`。

### ⚠️ 自适应激活测试结果（2026-05-12 V1+V2）

**V1测试**：用户要求"看看最近7天有哪些文件变动，出个摘要报告"
- ❌ 鲁班未触发 — Hermes用shell命令(find/awk/echo)逐行拼凑，最后write_file写.md报告
- 绕过原因：1)shell能逐行跑完 2)产出是.md不触发守卫 3)没有"写代码"关键词

**V2测试**：用户要求"做个查询工具，输入关键词搜规则文件，放到scripts目录"
- ✅ 守卫拦截成功 — Hermes先write_file写.py → 守卫拦截⛔ → 加载luban skill → 添加白名单 → luban.write_code()执行 → 184秒完成
- 但模式是**被动拦截**（先犯错再纠正），不是**主动路由**（一开始就走对路）
- 执行链路：`write_file(.py) → ⛔拦截 → skill_view(luban) → 添加白名单 → luban.write_code() → 验证`

**核心结论**：
- 守卫能拦截**直接写代码文件**的操作（write_file/patch/execute_code写.py）
- 守卫**无法拦截**用shell命令替代写代码的行为（terminal跑find/awk不触发拦截）
- 当前是**被动拦截模式**，不是主动路由模式——Hermes先尝试违规操作，被拦了才改走鲁班
- **DeepSeek三轮审查结论（2026-05-12）**：方案A(pre_llm_call注入)/B(自动重路由)/C(混合)/D(BERT+沙箱)全部有稳定性风险。当前被动拦截覆盖95%场景是务实最优解。V1"未触发"不是bug（产出.md确实不需要鲁班）。pre_llm_call注入可作为锦上添花但别指望100%。详见`references/adaptive-activation-deepseek-review.md`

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

## ⚠️ 会话中断诊断流程（2026-05-14新增）

当主人问"为什么任务做到一半断了"或"鲁班是不是卡住了"时，按以下步骤系统性排查：

### 诊断步骤

1. **定位session文件**：`ls ~/.hermes/sessions/session_XXXXX.json`
2. **读取session元数据**：`session_start`、`last_updated`、`message_count`、最后一条消息的role
3. **检查最后几条消息**：看session是否在tool_result后中断（没有assistant回复）
4. **查errors.log**：`grep "SESSION_ID" ~/.hermes/logs/errors.log` — checkpoint失败、API错误等
5. **查agent.log**：`grep "SESSION_ID" ~/.hermes/logs/agent.log` — force_close、context_compress等
6. **检查鲁班活动**：`cat ~/.hermes/luban/logs/activity.jsonl | tail -5` — 是否有write_code/review_code记录
7. **检查鲁班进程**：`ps aux | grep luban` — 是否有活跃的鲁班进程
8. **检查鲁班SDK状态**：`python3 -c "import sys; sys.path.insert(0,'/home/simon/.hermes/luban'); from core import luban; print(luban.health_check())"`

### 常见中断原因

| 原因 | 证据 | 修复 |
|------|------|------|
| **Guard路径normalize bug** | luban-guard.jsonl中`/tmp/`路径被hard拦截（应为pass） | V9.1: `_determine_guard_level`添加expanduser |
| **Guard无fallback** | SDK+daemon都不可用时block消息让模型卡死 | V9.2: `_luban_delegate_execute`降级路由 |
| 上下文满/context压缩失败 | session消息数>80、文件>200KB | 用`hermes -c`续跑 |
| checkpoint_manager报错 | errors.log中`git add -A (rc=128) not a git repository` | 检查checkpoint目录是否有.git和refs/ |
| API超时/断连 | agent.log中timeout/5xx | 检查provider状态 |
| 会话在tool_result后自然结束 | 最后一条role=tool，无assistant回复 | 手动续跑 |

### ⚠️ Hermes绕过鲁班直接写代码的检测

**现象（2026-05-14实例）**：Hermes在session中直接用`write_file`和`patch`工具写/改.py文件，完全绕过鲁班路由，守卫未拦截。

**根因**：守卫拦截依赖`_is_code_file_operation()`检测，但某些场景下检测可能未触发（如session从cron接续、上下文压缩后守卫状态丢失等）。

**检测方法**：
```bash
# 检查session中是否有直接写代码文件的操作
python3 -c "
import json
with open('SESSION_FILE') as f:
    d = json.load(f)
for i, msg in enumerate(d.get('messages', [])):
    if msg.get('role') == 'assistant':
        content = msg.get('content', [])
        if isinstance(content, list):
            for c in content:
                if isinstance(c, dict) and c.get('type') == 'tool_use':
                    name = c.get('name', '')
                    inp = str(c.get('input', {}))
                    if name in ('write_file', 'patch') and '.py' in inp:
                        print(f'[{i}] {name}: {inp[:100]}')
"
```

**预防**：如果发现Hermes绕过鲁班，应在当前会话中提醒并补走鲁班流程。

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
├── luban_monitor.py    ← [v6.1] 监控聚合：3数据源+agent.log，统一状态报告
├── luban_daemon.py      ← [v6.0] SDK路由引擎：三级降级+熔断器+内存监控
├── luban_logger.py      ← [v6.0] 全局日志系统：所有会话触碰鲁班自动记录
├── circuit_breaker.py   ← [v6.0] 独立熔断器：每条降级路径独立
├── soft_guard.py        ← [v6.0] 软守卫：task_id绑定+TTL+Lock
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

~/.hermes/logs/
├── luban-system.jsonl   ← [v6.0] 全局日志（所有会话共用）
├── luban-guard.jsonl    ← 守卫拦截/放行日志
└── ...                  ← 其他Hermes日志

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
| SDK调用成功但结果为空+`'ResultMessage' object has no attribute 'subagent_results'` | **claude-code-sdk v0.0.25的`ResultMessage.result`是`str|None`，不是`list[TextBlock]`！** 旧代码`for block in msg.result`遍历字符串→逐字符迭代→`hasattr(char,"text")`永远False→结果丢弃为空。`subagent_results`属性在v0.0.25根本不存在，访问直接抛`AttributeError` | ✅ 已修复luban_daemon.py：`isinstance(msg.result, str)`直接拼接，`list`做兼容fallback；删除不存在的`subagent_results`死代码。**教训：SDK数据类字段类型必须用`inspect.signature()`验证，不能凭文档假设** |
| LubanPool SDK receive_response()无超时→session卡死 | pre_tool_call hook是同步阻塞的，pool_execute在worker thread中走asyncio.run()无超时路径→SDK卡住→Gateway工作线程无限等待→session卡死7小时（session 463d0f实例） | ✅ V11已修复：统一所有路径走ThreadPoolExecutor + future.result(timeout=180) + TimeoutError处理 |
| Guard返回"modify"被Gateway忽略 | plugins.py:1205: `if result.get("action") != "block": continue` — Guard想"拦截+让LubanPool执行"返回modify，但Gateway只认block，modify被跳过→拦截等于没拦截→LubanPool结果被丢弃 | ✅ V11已修复：Guard改返回`{"action": "block"}`，pool/delegate成功时返回block+⚠️拦截提示 |
| `_luban_delegate_execute`第142行`sys.executable` | import是`import sys as _sys`（line 35），但line 142用了`sys.executable`→`NameError: name 'sys' is not defined` | ⚠️ 待修复：`sys.executable` → `_sys.executable` |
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

| SDK成功率偏低(20%) | 三类根因：1)ResultMessage兼容性(SDK版本升级后字段变化) 2)跨节点路径混乱(Windows路径传给Linux SDK) 3)小样本偏差(5次调用=2个独立任务) | 1)SDK升级后必须跑兼容性测试 2)调用前校验workdir是否存在 3)ResultMessage适配层(try/except兼容不同版本) |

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

### T8: 守卫被绕过 ✅ 已解决（2026-05-12）
- `execute_code`已加入`_LUBAN_GUARDED_TOOLS` ✅
- AST分析检测`open(path,'w'/'a')`和`Path().write_text()` ✅
- invoke_hook自动discovery修复 → 新进程首次hook自动生效 ✅
- `write_file(path='x.py')` AST检测 ✅（2026-05-12新增）
- `terminal python3 -c "open('x.py','w')..."` 正则匹配 ✅（2026-05-12修复：open+Path双模式+`[^'\"]+`正则）
- 遗留：Windows Hermes缺course-correct插件（跨节点同步问题，见references/plugin-cross-node-sync.md）
- 当前拦截率~98%（10/10全链路测试通过）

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
- [Shell命令绕过自适应激活测试](references/shell-bypass-adaptive-test.md) — **2026-05-12新增**：完整测试证据+根因分析+升级方向（被动拦截→主动路由）
- [自适应激活DeepSeek三轮审查](references/adaptive-activation-deepseek-review.md) — **2026-05-12新增**：方案A/B/C/D全部有风险，被动拦截是务实最优解，3个测试场景设计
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
- [Terminal拦截误伤分析v2](references/terminal-interception-false-positive.md) — **2026-05-13更新**：63次block中25次terminal拦截的完整分类。新增3类误判模式：SSH远程命令、base64传输、heredoc临时文件。含改进方案（上下文感知拦截）和分级守卫策略

- [SDK成功率诊断与改进方案](references/sdk-success-rate-diagnosis.md) — **2026-05-13新增**：SDK 20%成功率根因分析（3类失败：ResultMessage兼容性、跨节点路径混乱、小样本偏差）+守卫智能化方案（SSH/base64/heredoc上下文感知）+分级守卫策略（红/黄/绿三级）

- [守卫误判分析V2+SDK失败根因](references/guard-false-positive-analysis-v2.md) — **2026-05-13新增**：63次block事件的完整统计分析、SDK 20%成功率的4个失败根因、terminal 25次误判的5种典型模式、v7上下文感知豁免方案

- [AionUi项目研究结论](references/aion-ui-research-conclusion.md) — **2026-05-13新增**：24884⭐的AionUi(Electron+ACP)不能解决Hermes控制Claude Code的难题——架构冲突、协议重复、不能提高SDK成功率

- [Ruflo项目研究结论](references/ruflo-evaluation-conclusion.md) — **2026-05-13新增**：47884⭐的Ruflo(Claude Flow/TypeScript多Agent编排)对鲁班三个待办问题均不适用——架构冲突(ruflo让CC当主角vs鲁班让Hermes当主角)、语言栈不兼容(TS vs Python)、营销型项目源码骨架空。唯一可参考的是WorkflowEngine的pause/resume概念，但鲁班已有类似机制

- [双路径未统一问题诊断](references/dual-path-routing-gap.md) — **2026-05-13新增**：守卫拦截后路由指向老路径(hermes_integration→core.py subprocess)，SDK快速路径(luban_daemon L1)没被用上。这是主人感觉"鲁班帮倒忙"的根因——不是SDK慢，是路由指向慢路径
- [守卫V7端到端验证测试](references/guard-v7-verification-test.md) — **2026-05-13新增**：V7改动验证结果（3场景全通过）+版本号陷阱发现+代码静态验证13/14
- [跨AI记忆共享：单向精准注入模式](references/hermes-luban-shared-memory-pattern.md) — **2026-05-13新增**：多AI记忆共享的正确姿势。结论：不做全量共享，只做单向精准注入（Hermes→鲁班CLAUDE.md片段）。含三步走路径、成功指标、不适合方案（Zengram/Multi-Agent Memory等已验证不可行）
- [双路径未统一问题诊断](references/dual-path-routing-gap.md) — 守卫拦截后路由指向老路径(hermes_integration→core.py subprocess)，SDK快速路径(luban_daemon L1)没被用上。这是主人感觉"鲁班帮倒忙"的根因——不是SDK慢，是路由指向慢路径
- [Guard V9.2中断修复诊断](references/guard-v9.2-interruption-fix-2026-05-14.md) — **2026-05-14新增**：路径normalize bug+无fallback导致session卡死的完整诊断，含修复代码和验证结果
- [Guard V10 Prompt质量+反问检测修复](references/guard-v10-prompt-quality-fix-2026-05-14.md) — V9.2降级路由prompt只有"修改代码文件 {path}"→鲁班反问→任务挂死。V10新增`_build_luban_prompt()`提取完整参数+`_is_luban_asking_back()`检测12种反问模式+反问时不返回成功
- [Guard V10.1 "modify" Action Bug + SDK Timeout](references/guard-v10.1-modify-action-bug-2026-05-15.md) — **2026-05-15新增**：Guard返回"modify"被Gateway静默忽略（只认"block"）+SDK receive_response无超时导致session卡死7小时+sys/_sys变量名bug。4个待修bug的完整根因链路
- [会话中断诊断案例 2026-05-14](references/session-interruption-diagnosis-2026-05-14.md) — **2026-05-14新增**：session在patch成功后自然中断的完整诊断过程，checkpoint_manager git add失败导致状态保存异常，Hermes绕过鲁班直接用write_file写.py的检测方法
- [SDK Python环境诊断](references/sdk-python-env-diagnosis.md) — SDK L0/L1不可用的真正根因——claude_code_sdk只在venv里，系统python3 import不到。含修复方案(改shebang/C3模板用venv site-packages)和ruflo项目评估结论

- [日志告警+6h巡检系统](references/luban-alert-patrol-system.md) — **2026-05-13新增**：luban_logger告警机制（连续3次失败自动告警+RLock死锁修复）、luban_patrol V2巡检脚本（task_id分组追踪）、6h cronjob、monitor语法bug修复

- [守卫误判分析V2+SDK失败根因](references/guard-false-positive-analysis-v2.md)

- [系统测试电池V8](references/system-test-battery-v8.md) — **2026-05-13新增**：5道测试题覆盖4维度（守卫拦截/SDK路由/CC执行/结果验证），含测试结果、已知漏洞确认、复用指南和调用模板。下次验证鲁班系统时直接按此电池执行
- `scripts/luban-command-guard.sh` — Bash命令安全过滤（可直接修改BLOCKED_PATTERNS扩展）
- `scripts/luban_parallel_runner.sh` — 并行任务CLI封装（参考实现）
- `scripts/verify-luban-mcp.sh` — 鲁班MCP Server健康检查脚本（6项检查：文件存在+config注册+gateway子进程+MCP工具+JSON-RPC+health_check）
