# Memory Steward 基线统计

定期记录记忆库分布，供cron agent对比检测异常。

## 2026-05-14 快照

### 记忆总量
| 指标 | 数值 |
|------|------|
| 活跃记忆 | 1,880 |
| 墓碑记忆 | 1 |
| 总计 | 1,881 |
| L1/DB漂移 | 0 (一致) |

### 活跃记忆来源类型分布
| source_type | 数量 | 占比 |
|-------------|------|------|
| active_decision | 1,218 | 64.8% |
| fact | 264 | 14.0% |
| passive_decision | 192 | 10.2% |
| preference | 160 | 8.5% |
| steward | 29 | 1.5% |
| correction | 16 | 0.9% |
| user_correction | 1 | 0.05% |

### 活跃记忆分类分布
| category | 数量 | 占比 |
|----------|------|------|
| project | 1,302 | 69.3% |
| context | 253 | 13.5% |
| preference | 224 | 11.9% |
| correction | 100 | 5.3% |
| lesson | 1 | 0.05% |

### 会话状态分布
| status | 数量 |
|--------|------|
| BATCH_DIGESTED | 2,744 |

### 异常指标
- truly_missed: 174 个会话
- 0消息BATCH_DIGESTED用户会话: 136 个

## 2026-05-16 快照

### 会话处理状态
| 指标 | 数值 |
|------|------|
| state.db总会话 | 5,181 |
| steward.db已处理 | 5,181 (100%) |
| 未处理 | 0 |
| 记忆总数(DB) | 2,137 |

### 会话状态分布
| status | 数量 |
|--------|------|
| BATCH_DIGESTED | 5,181 |

## 如何使用

Cron agent 报告时可对比：
- 活跃记忆数是否异常增长/减少（日增>50需关注）
- source_type分布是否偏移（active_decision占比骤降可能说明提取逻辑问题）
- truly_missed持续>100建议低峰运行补救
