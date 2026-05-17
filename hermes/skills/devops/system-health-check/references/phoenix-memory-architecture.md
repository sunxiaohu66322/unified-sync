# Phoenix不死鸟记忆架构

## 三层记忆体系

Phoenix记忆系统由6个模块组成，分三层：

### L0 — 短期记忆（会话级，内存）
- `MemorySystem.short_term` — 最近10条对话，内存中，会话结束归档到conversations/
- `SessionMemory` — 会话级临时记忆，max 50条，LRU淘汰，importance≥4或access≥3的条目可持久化

### L1 — 工作记忆（事实+纠正，JSON）
- `MemorySystem.facts` → `~/.hermes/phoenix/data/memory/facts.json`
  - facts数组：每条含content/category/importance/weight/access_count/decay
  - corrections数组：用户纠正过的错误，importance=10，永不decay
  - 自动提取：关键词匹配（"记住"→permanent, "不对"→correction, "决定"→decision, "我叫"→personal）
- `LayeredMemory.L2` → `~/.hermes/phoenix/data/memory_l2.json`
  - 按category分组的扁平事实字典

### L2 — 长期记忆（用户+项目+历史，JSON）
- `MemorySystem.user_profile` → `user_profile.json`（name/role/preferences）
- `MemorySystem.projects` → `projects.json`（项目列表+状态）
- `LayeredMemory.L3` → `memory_l3.json`（记录库）
- `StructuredMemory` → `user_context.json` + `history_context.json` + `memory_facts.json`
  - DeerFlow风格：work_context/personal_context/top_of_mind分区

### KG — 知识图谱（零LLM）
- `SelfWiringKG` → `~/.hermes/phoenix/data/self_wiring_kg.json`
  - 自动提取实体（person/company/tool/platform/system）
  - 自动连线关系（uses/works_at/prefers/built/integrates）
  - 纯正则，零LLM调用

### AE — 自动提取引擎
- `AutoExtractor` → `~/.hermes/phoenix/data/extracted_memories.json`
  - 5类规则提取：preference/environment/correction/fact/skill
  - 噪音过滤（太短/嗯哦好等）
  - 长内容优先归一化（避免一句话拆多条子串）
  - 可选LLM提取（需ANTHROPIC_API_KEY，用claude-3-haiku）

### MR — 记忆提炼
- `MemoryRefiner` — 清理/分类推断/重要性评分/标签提取
  - 原位修改extracted_memories.json

## 数据文件位置

```
~/.hermes/phoenix/data/
├── memory/
│   ├── facts.json          ← MemorySystem.facts + corrections
│   ├── user_profile.json   ← MemorySystem.user_profile
│   ├── projects.json       ← MemorySystem.projects
│   └── conversations/      ← 归档的对话历史
│   ├── session_YYYY-MM-DD.json ← 每日会话摘要
│   └── checkpoints.json    ← 显式检查点
├── memory_l2.json          ← LayeredMemory L2事实
├── memory_l3.json          ← LayeredMemory L3记录
├── self_wiring_kg.json     ← SelfWiringKG知识图谱
├── extracted_memories.json ← AutoExtractor提取结果
├── long_term_memory.json   ← PhoenixMemory长期记忆
├── diary.json              ← PhoenixMemory日记
├── knowledge_graph.json    ← PhoenixMemory知识图谱（与self_wiring_kg.json不同）
├── session_memory.json     ← PhoenixMemory会话记忆
├── user_context.json       ← StructuredMemory用户上下文
├── history_context.json    ← StructuredMemory历史上下文
├── memory_facts.json       ← StructuredMemory事实
└── evolution.json          ← 进化引擎数据
```

## 集成层（phoenix-full插件）修复记录

### Bug 1: px.diary不存在
- **根因**: Phoenix类没有`diary`属性，但hooks.py和__init__.py都调用了`px.diary.write()`和`px.diary.append_session_summary()`
- **修复**: 改用`memory_auto._write_diary()`写日记 + `memory_system.save_session_summary()`保存摘要
- **影响文件**: `plugins/phoenix-full/__init__.py`的`_on_session_finalize` + `phoenix/integration/hooks.py`的`on_session_end`

### Bug 2: extract_memory返回类型错误
- **根因**: `Phoenix.extract_memory()`调用`MemorySystem.process_message()`，返回str("permanent"/"correction"/"fact")或None。但hooks.py的`on_user_message`按list处理：`memories[:3]`和`m.content[:100]`
- **修复**: hooks不再按list处理，改存`phoenix_memory_type`字符串
- **影响文件**: `phoenix/integration/hooks.py`的`on_user_message`

### Bug 3: session_memory不在Phoenix类
- **根因**: hooks.py的`on_session_end`调用`self.phoenix.session_memory.extract_persistent()`，但Phoenix类没有`session_memory`属性。session_memory是unified_memory.py的模块级单例
- **修复**: 从`phoenix.memory.unified_memory`导入`session_memory`
- **影响文件**: `phoenix/integration/hooks.py`的`on_session_end` + `plugins/phoenix-full/__init__.py`的`_on_session_finalize`

### 修复后的数据流

```
用户消息 → _on_pre_gateway_dispatch
  1. px.extract_memory(message) → MemorySystem.process_message → facts.json
  2. phoenix_memory.on_message(message) → AutoExtractor + KG + diary
  3. self_wiring_kg.wire(message) → self_wiring_kg.json

会话结束 → _on_session_finalize
  1. px.evolve() → 进化检查
  2. session_memory.extract_persistent() → 提取持久化候选
  3. memory_system._add_fact() → 写入facts.json
  4. phoenix_memory._write_diary() → diary.json
  5. memory_system.save_session_summary() → session_YYYY-MM-DD.json
```

## import路径陷阱

`phoenix.py`文件名和`phoenix`包名冲突。在Hermes实际运行时plugin loader会正确处理路径，但手动测试时：
- `from phoenix import Phoenix` → 导入phoenix.py文件（正确）
- `from phoenix.integration.memory_auto import phoenix_memory` → ModuleNotFoundError（冲突）
- 解决：在phoenix目录内测试时用`from memory.auto_extract import AutoExtractor`等相对路径