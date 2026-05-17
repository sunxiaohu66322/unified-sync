# 🦅 不死鸟 Phoenix V5.1 — 完整架构

## 七大模块

```
┌─────────────────────────────────────────────────────────────┐
│                    不死鸟 Phoenix V5.1                        │
├─────────┬─────────┬─────────┬─────────┬─────────┬──────────┤
│ ① Core  │ ② Router│③ Executor│ ④ Memory│⑤ SelfHeal│⑥ Integrate│
│ 配置中心 │ 路由引擎 │ 执行管道  │ 记忆系统 │ 自愈进化  │ 集成桥梁  │
└────┬────┴────┬────┴────┬────┴────┬────┴────┬────┴─────┬────┘
     │         │         │         │         │          │
     └─────────┴─────────┴────⑦ Security────────────────┘
                           安全防护层
```

### ① Core — 配置中心
- `core/config.py` — 统一配置管理（dot-path访问、深度合并）
- `core/state.py` — 应用状态管理（事件驱动）
- `core/task.py` — 任务管理（创建、追踪、清理）

### ② Router — 路由引擎
- `router/engine.py` — 任务分类 + 模型选择 + 熔断检查
- 分类器：正则匹配（零成本），不调LLM
- 决策流：分类 → 查表 → 熔断检查 → 预算检查 → 返回

### ③ Executor — 执行管道
- `executor/pipeline.py` — 完整执行管道（提取→路由→压缩→存储）
- `executor/micro_compact.py` — 微压缩（tool结果>500字符自动压缩）
- `executor/deep_compact.py` — 深度压缩（上下文超限时）
- `executor/circuit_breaker.py` — 熔断器（模型失败自动切换）
- `executor/skill_loader.py` — 技能懒加载

### ④ Memory — 记忆系统
- `memory/auto_extract.py` — 自动提取（从对话中提取事实/偏好/修正）
- `memory/session.py` — 会话记忆（当前对话上下文）
- `memory/knowledge_graph.py` — 知识图谱（实体+关系）
- `memory/diary.py` — 日记系统（事件记录）
- `memory/sync.py` — 长期同步（session → long_term_memory.json）

### ⑤ Self-heal — 自愈进化
- `self_heal/antibody.py` — 抗体库（错误模式→自动修复）
- `self_heal/evolution.py` — 进化引擎（延迟追踪、性能优化）

### ⑥ Integration — 集成桥梁
- `integration/gateway_api.py` — Gateway统一接口（单例）
- `integration/hermes_bridge.py` — Hermes完整桥接
- `integration/hooks.py` — 生命周期钩子
- `integration/cron_sync.py` — 定时同步
- `integration/startup.py` — 启动初始化

### ⑦ Security — 安全防护（在config中）
- API Key保护（绝不明文输出）
- 频率限制（每日消息上限）
- 预算控制（月度/日度额度）
- 敏感操作审批

---

## 模型矩阵（4家供应商）

### 供应商
| 代号 | 厂商 | 特点 |
|------|------|------|
| MIMO | 小米 | 便宜、快速、中文好 |
| Claude | Anthropic | 推理最强、代码最好 |
| GPT | OpenAI | 全能、稳定 |
| Gemini | Google | 视觉最强、多模态 |

### 任务 → 模型映射

| 任务 | 主力模型 | 备选 | 应急 | 说明 |
|------|---------|------|------|------|
| **routing** | mimo-v2-flash | gemini-2.5-flash-lite | gpt-5.4-nano | 只分类，要最快最便宜 |
| **chat** | mimo-v2.5 | gpt-5.4-mini | gemini-2.5-flash | 日常对话，性价比优先 |
| **code_small** | mimo-v2.5 | gpt-5.4-mini | claude-haiku-4.5 | 小改动、配置、单行修复 |
| **code_medium** | claude-sonnet-4.6 | gpt-5.4 | mimo-v2-pro | 写函数、修bug、中等复杂度 |
| **code_large** | claude-opus-4.7 | claude-opus-4.6 | gpt-5.5 | 高复杂重构、系统改造、大工程 |
| **reasoning_light** | mimo-v2.5 | gpt-5.4-mini | gemini-2.5-flash | 简单分析、快速判断 |
| **reasoning** | claude-opus-4.7 | gpt-5.5 | gemini-2.5-pro | 深度推理、架构决策、复杂分析 |
| **subtask** | gpt-5.4-mini | mimo-v2-flash | claude-haiku-4.5 | 子任务执行、分身工作 |
| **vision** | gemini-3-flash | gemini-2.5-pro | mimo-v2-omni | 看图、截图分析、OCR |

### 任务分类规则

```
用户消息进来
  ↓
是否有图片/视频/音频？
  ├─ 是 → vision
  └─ 否
      ↓
正则匹配（零成本）
  ├─ 简单问候/确认 → chat
  ├─ 代码关键词 → code_small/medium/large
  ├─ 推理关键词 → reasoning_light/reasoning
  ├─ 委托/子任务 → subtask
  └─ 其他 → chat
```

### 熔断机制

```
模型调用失败
  ↓
记录失败次数
  ↓
连续失败3次 → 熔断打开
  ↓
60秒冷却 → 半开状态
  ↓
重试成功 → 熔断关闭
重试失败 → 再次熔断
  ↓
主模型+备选都熔断 → 启用应急模型
```

### 预算控制

```
月度限额: $50
日度限额: $5
单次限额: $5
  ↓
超限 → 自动降级到免费模型
  ↓
所有模型都超限 → 返回提示"预算已用完"
```

---

## 数据流

```
用户消息
  ↓
Gateway接收
  ↓
Phoenix路由 → 选择模型
  ↓
AIAgent执行 → 调用模型API
  ↓
结果返回
  ↓
Memory提取 → 自动存储记忆
  ↓
反馈闭环 → 报告模型表现
  ↓
响应返回用户
```

---

## 文件结构

```
~/.hermes/phoenix/
├── __init__.py              # 包入口
├── phoenix.py               # 主类（统一入口）
├── config.json              # 路由配置
├── cli.py                   # CLI工具
├── core/                    # ① 配置中心
│   ├── config.py
│   ├── state.py
│   └── task.py
├── router/                  # ② 路由引擎
│   └── engine.py
├── executor/                # ③ 执行管道
│   ├── pipeline.py
│   ├── micro_compact.py
│   ├── deep_compact.py
│   ├── circuit_breaker.py
│   └── skill_loader.py
├── memory/                  # ④ 记忆系统
│   ├── auto_extract.py
│   ├── session.py
│   ├── knowledge_graph.py
│   ├── diary.py
│   └── sync.py
├── self_heal/               # ⑤ 自愈进化
│   ├── antibody.py
│   └── evolution.py
├── integration/             # ⑥ 集成桥梁
│   ├── gateway_api.py
│   ├── hermes_bridge.py
│   ├── hooks.py
│   ├── cron_sync.py
│   └── startup.py
├── skills/                  # 技能系统
│   └── phoenix_skills.py
├── data/                    # 数据存储
│   ├── long_term_memory.json
│   ├── kg.json
│   ├── diary.json
│   ├── antibodies.json
│   ├── evolution.json
│   ├── extracted_memories.json
│   └── state.json
├── reports/                 # 报告
│   └── phoenix_route_map.md
└── tests/                   # 测试
    ├── test_phoenix_v2_smoke.py
    ├── test_session_memory.py
    ├── test_skill_system.py
    └── test_state_event.py
```
