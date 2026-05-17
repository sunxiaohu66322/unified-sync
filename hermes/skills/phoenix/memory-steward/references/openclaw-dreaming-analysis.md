# OpenClaw Dreaming 竞品分析（2026-05-12）

## 来源

主人要求评估 OpenClaw（龙虾）的梦境系统对 Hermes 记忆体系的借鉴价值。
仓库：https://github.com/openclaw/openclaw

## 龙虾梦境系统架构

### 核心机制

Dreaming 是 `memory-core` 插件的后台记忆巩固系统，2026.4.5 上线，🧪 实验性功能，**默认关闭**。

### 三阶段模型

1. **Light（浅睡）**：扫描近期 daily memory + recall store，去重，打信号标签。**不写入长期记忆**
2. **REM（快速眼动）**：提取主题、发现重复模式、生成反思摘要，写入 DREAMS.md。**不写入长期记忆**
3. **Deep（深睡）**：六维加权评分，三道门槛，通过后写入 MEMORY.md

### 六维加权评分

- 情感强度（文本情感分析）
- 关联密度（与其他记忆的连接数）
- 访问频率
- 创建者权重
- 结构化程度
- 时间衰减补偿

### 三道晋升门槛

- minScore ≥ 0.8
- minRecallCount ≥ 3
- minUniqueQueries ≥ 3

### 调度

默认凌晨3点（UTC+8）自动运行，处理过去24小时记忆碎片。

### 存储结构

- `MEMORY.md` — 长期记忆（每次对话加载）
- `memory/YYYY-MM-DD.md` — 每日日志（短期记忆）
- `DREAMS.md` — 梦境日记（人类可读）
- `memory/.dreams/` — 机器状态（recall store、phase signals、checkpoints、locks）
- SQLite 向量索引（BM25 + 向量相似度混合搜索）

### Memory Wiki（可选插件）

结构化"记忆宫殿"，支持确定性页面布局、claims 声明、矛盾追踪、机器可读摘要。

## 对比评估

### 龙虾有而 Hermes 没有的（值得借鉴）

1. **Recall Store（召回计数器）**：记录每条记忆被"唤醒"的次数，作为晋升门槛的客观信号。Hermes 的 Memory Steward 无此维度。
2. **人类可读梦境日记（DREAMS.md）**：记忆整理过程写成 Markdown 供人审查。Hermes 的记忆变更存在 JSON 里，不直观。

### 龙虾有但 Hermes 已有更好版本的（不借鉴）

1. **三阶段模型** → Hermes 的 Memory Steward 已有等价流程（阶段0盲区补扫→阶段1新会话→阶段2 LLM提取），且更及时（实时 vs 一天一次）
2. **六维加权评分** → 实际执行中各维度都是 LLM 估算，Hermes 用 LLM 直接判断效果等价，还少了6个权重调参
3. **凌晨3点定时触发** → Hermes 实时扫描 + cron 更及时
4. **Memory Wiki** → Hermes 已有 Phoenix KG + Wiki-KG 桥梁

### 核心结论

龙虾梦境系统的创新在于**用人类睡眠隐喻包装记忆整理流程**，营销成功但工程上不比 Hermes 现有方案更强。Hermes 的 Memory Steward + Phoenix 三层记忆已全面覆盖且更优。

## 可落地的改进（2项）

1. **Recall 计数器**：给 Memory Steward 加 `recall_count` 字段，记录每条记忆被 session_search 命中的次数
2. **记忆变更日志**：每次 cron 运行后生成 `~/.hermes/memory-steward/changelog.md`（新增/更新/删除摘要）
