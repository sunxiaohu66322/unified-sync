# OpenClaw 龙虾梦境系统 vs Hermes 记忆体系 — 对比评估

> 来源：2026-05-12 用户要求研究 OpenClaw 的梦境系统，评估是否有可借鉴之处。
> 仓库：https://github.com/openclaw/openclaw

## 龙虾梦境系统核心机制

OpenClaw 的"梦境"是**空闲时间记忆整理**的隐喻：

1. **三阶段模型**：Encoding（编码）→ Consolidation（巩固）→ Recall（回忆）
2. **六维评分**：每条记忆按 recency、frequency、importance、emotional_weight、connection_density、decay_rate 六维度评分
3. **凌晨定时触发**：模拟人类睡眠时的记忆整理，在空闲时段运行
4. **记忆衰减**：未访问的记忆随时间衰减，高频访问的记忆被强化
5. **关联网络**：记忆之间建立语义关联，形成知识图谱

## Hermes 现有记忆体系

| 层级 | 组件 | 功能 |
|------|------|------|
| L0 | Memory Steward | 实时扫描Sessions API，提取决策/偏好/事实 |
| L1 | Phoenix facts.json | 扁平记忆存储，注入每轮对话 |
| L2 | steward.db (SQLite) | 结构化记忆，1762+条，4种分类 |
| KG | Wiki知识图谱 | 记忆间关联，→Wiki[[key]] 语法 |
| Skills | 技能库 | 程序性记忆，可执行工作流 |
| error-deep-memory | 错误加深记忆 | 犯错时强制刻入教训 |

## 逐项对比

### 1. 三阶段模型 vs Hermes 实时扫描
- **龙虾**：Encoding→Consolidation→Recall，分阶段处理
- **Hermes**：实时扫描+即时写入，无显式阶段
- **评估**：❌ **不借鉴**。Hermes 实时扫描更高效，龙虾的三阶段是理论优雅但实际延迟更高。Hermes 已有 REALTIME_CAPTURED→LLM提取→写入 的流水线。

### 2. 六维评分 vs Hermes importance 单维
- **龙虾**：6维度综合评分，更精细
- **Hermes**：单维 importance (1-10) + 4种分类 (project/context/preference/correction/lesson)
- **评估**：❌ **不借鉴**。六维评分增加LLM调用成本和延迟，而 importance + category 已足够驱动当前记忆管理（墓碑、衰减、注入优先级）。ROI太低。

### 3. 凌晨定时触发 vs Hermes Cron
- **龙虾**：凌晨空闲时运行记忆整理
- **Hermes**：Cron 每5分钟实时扫描
- **评估**：❌ **不借鉴**。Hermes 的实时扫描远优于批量凌晨整理。信息延迟=决策延迟。

### 4. 记忆衰减 vs Hermes 墓碑机制
- **龙虾**：未访问记忆随时间衰减（decay_rate维度）
- **Hermes**：墓碑机制（tombstone），显式标记废弃
- **评估**：⚠️ **部分借鉴**。衰减是连续的，墓碑是二值的。但 Hermes 的 recall_count 现在提供了衰减的客观信号——长期 recall_count=0 的记忆就是自然衰减的候选。不需要额外的 decay_rate 维度。

### 5. 关联网络 vs Hermes Wiki-KG
- **龙虾**：记忆间语义关联
- **Hermes**：→Wiki[[key]] 语法，已有知识图谱
- **评估**：❌ **不借鉴**。Hermes 已有等价甚至更强的关联系统。

### 6. Recall 计数器 — ✅ 唯一值得借鉴
- **龙虾**：frequency 维度追踪记忆被访问次数
- **Hermes**：之前没有这个字段
- **评估**：✅ **已借鉴**。添加了 `recall_count` 字段，search_memories 时自动递增。这是客观信号，比 LLM 主观判断 importance 更可靠。

## 结论

**"如果真的这么好，为什么 Hermes 没有用？"**

因为 Hermes 在大多数维度已有更优方案：
- 实时扫描 > 批量凌晨整理
- importance + category > 六维评分（ROI）
- 墓碑 + recall_count > 衰减曲线
- Wiki-KG > 关联网络

**唯一值得借鉴的**：recall 计数器（已实现）。其余是理论优雅但实践ROI低的方案。

## 附加借鉴：Changelog

龙虾梦境系统有"梦境日志"概念——记录每次整理做了什么。Hermes 之前缺少这个，现已添加 changelog.md。
