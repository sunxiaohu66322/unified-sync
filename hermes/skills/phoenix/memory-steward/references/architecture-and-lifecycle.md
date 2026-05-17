# Memory Steward 架构与流程详解

> 本文件从 SKILL.md 迁出，减少主文件体积。包含完整架构、数据流、生命周期管理、衰减机制等详细内容。

## 系统架构

外挂型会话记忆整理系统，架构于Hermes/Phoenix外部，不侵入源码。

### 数据流

```
Sessions API → 阶段0(盲区补扫) → 阶段1(新会话处理) → 阶段2(REALTIME_CAPTURED LLM提取)
     ↓                ↓                    ↓                        ↓
 session_state    session_state         session_state         memories + facts.json
```

### 存储双写

- **steward.db** (`~/.hermes/memory-steward/data/steward.db`): 主存储，memories + session_state 两张表
- **facts.json** (`~/.hermes/phoenix/data/memory/facts.json`): Phoenix L1 层同步副本，预检脚本读取此文件

## 记忆层级

| 层级 | 名称 | 存储 | 说明 |
|------|------|------|------|
| L0 | 原始对话 | Hermes sessions | 未处理，需阶段2提取 |
| L1 | 事实 | steward.db memories + facts.json | 提取后的结构化事实 |
| L2 | 知识图谱 | 未来扩展 | 关联推理 |
| KG | 知识库 | 未来扩展 | 深度知识 |

## 记忆生命周期

```
active → suspended → tombstone
  ↑         ↓
  └─(re-confirmed)
```

- **active**: 正常活跃记忆，可被召回
- **suspended**: 休眠记忆（衰减降级）。长时间未被确认的记忆自动降级，不计入facts.json active数
- **tombstone**: 已确认过时的记忆，标记有tombstone_reason和tombstone_time

衰减机制：cron batch运行时执行衰减检查，将长期未确认的active记忆降级为suspended。

## 会话状态生命周期

```
UNPROCESSED → REALTIME_CAPTURED → BATCH_DIGESTED
```

- **UNPROCESSED**: 新发现的会话，等待处理
- **REALTIME_CAPTURED**: 阶段1已识别有价值的会话，等待阶段2 LLM提取
- **BATCH_DIGESTED**: 已完成处理（包括0消息的空会话）

## 预检输出解读

预检中的 `facts.json: OK:NNNNactive,Ntomb,NNNNtotal` 来自 facts.json 的实际统计。

> ⚠️ **drift 只检查 active 计数**：drift=0 仅意味着 DB.active == facts.json.active。tombstone 计数可能不一致。

## 常见预检警告

| 警告 | 含义 | 处理 |
|------|------|------|
| ⚠️ truly_missed > 100 | 有会话未被扫描 | 低峰期运行 `detect-missed-extractions.sh --reset` |
| ⚠️ 0消息BATCH_DIGESTED | 空会话被标记 | 已知常态，无需告警 |
| ⚠️ UNPROCESSED积压 | 新会话未处理 | 检查cron是否正常运行 |
| ✅ drift=0 | DB与facts.json active数一致 | 健康 |

## 记忆分类分布（2026-05-15基线）

project 71.5% | context 12.3% | preference 10.9% | correction 5.2% | lesson 0.1%

异常信号：preference/correction 占比突增(>20%) 可能是提取逻辑误判。