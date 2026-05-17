# GitHub开源项目调研 — 系统自检审计借鉴（2026-05-11）

## 调研目的

在设计系统自检审计技能前，搜索GitHub同类项目找开发灵感和可借鉴要素。

## 调研结果

### 1. guard0-ai/g0 — AI Agent安全审计框架 ⭐⭐⭐
- **定位**：AI Agent的"背景调查"——发现组件→评估风险→对抗测试→监控合规
- **规模**：1,180+安全规则，12域，1,200+对抗测试payload，10个合规标准
- **核心命令**：`g0 scan`/`g0 inventory`/`g0 gate`/`g0 daemon`/`g0 test`
- **12域分类**：Goal Integrity / Tool Safety / Identity & Access / Supply Chain / Code Execution / Memory & Context / Data Leakage / Cascading Failures / Human Oversight / Inter-Agent / Reliability Bounds / Rogue Agent
- **CI/CD gate**：评分制+阈值门控（`--min-score 80 --min-grade B`）
- **daemon监控**：skill drift、config变化、IOC告警
- **ClawHavoc**：1,184+恶意skill，2个活跃CVE（CVSS 8.8/9.9）
- **DeepSeek论证结论**：12域分类(1/5不采纳)、daemon监控(1/5不采纳)、CI/CD gate评分制(2/5不采纳)——我们是升级兼容性守卫不是通用安全审计

### 2. yottayoshida/omamori — AI CLI命令防护 ⭐⭐
- **定位**：AI CLI工具的护身符——阻止危险命令+防自禁+审计链
- **双层防御**：PATH shim（拦截命令名）+ Hook层（捕获规避模式）
- **HMAC-SHA256审计链**：签名+hash链式连接，防篡改可验证
- **上下文感知**：rm -rf target/放行，rm -rf src/阻止
- **性能**：Hook检查 ~1µs阻止，~57µs放行
- **限制**：仅macOS
- **DeepSeek论证结论**：HMAC审计链(2/5不采纳)——SHA256+chmod 600够用，HMAC密钥管理引入新复杂度

### 3. EvolvingAgentsLabs/evolving-memory — 生物启发式记忆系统 ⭐⭐
- **定位**：LLM Agent的程序性记忆——经验回放而非文档检索
- **三层架构**：Waking State(捕获) → Dream Engine(整理) → Cognitive Router(决策)
- **梦周期5阶段**：ISA迁移→SWS(提取约束)→REM(层级分块)→Consolidation(拓扑连线)→Compaction(压缩)
- **ISA指令集**：16个opcode替代JSON，74% token节省
- **认知路由**：ZERO_SHOT / MEMORY_TRAVERSAL / CONTEXT_JUMP
- **关键洞察**：LLM没有程序性记忆——每次对话从零开始，没有机制通过重复练习改进
- **EXTRACT_CONSTRAINT**：从执行trace中提取负面约束——"错误加深记忆"技能的灵感来源

### 4. Tencent/AI-Infra-Guard — MCP/Agent安全扫描
- 14大类安全风险检测，MCP Server和Agent Skill双维度
- 供应链审计：skill来源可信度评分

### 5. DashClaw — Agent决策基础设施
- 风险阈值策略+决策拦截
- 决策日志：所有Agent决策可审计

### 6. AgentWard — MCP最小权限
- 最小权限策略：MCP服务器只暴露必要工具
- 权限边界审计
- **DeepSeek论证结论**：MCP权限(3/5部分采纳)→在mcp_status维度加tool_counts字段

### 7. Oktsec — Agent风险评分
- 通信模式风险评分+会话追踪+AI威胁分析+隔离队列

## 唯一落地项

collector.py v1.2：mcp_status维度新增tool_counts字段，从config.yaml逐行解析MCP server列表（避免正则匹配子键的bug）。

## 教训

1. **借鉴≠照抄**：g0有12域是因为它是通用安全审计，我们是升级兼容性守卫，8维度已够
2. **先论证再声称**：不能先写"已落地"再补DeepSeek审查
3. **正则解析YAML不可靠**：最初用正则匹配mcp_servers下的键，结果把整个config.yaml的所有键都抓进来了。改用逐行解析+缩进判断才正确
