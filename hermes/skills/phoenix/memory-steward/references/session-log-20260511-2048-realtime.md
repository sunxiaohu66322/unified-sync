# Session Log #136 — Realtime轮 · 2026-05-11 20:48

## 铁律遵守：✅ 全部遵守
预检→python3 realtime→2b补救→4段报告

## 执行序列
1. **预检** (pre-scan-checks.sh)：解救44个UNPROCESSED，无0消息RC，drift=-2
2. **Realtime扫描**：阶段1新发现0，阶段2处理3/3个RC会话
3. **xf-yun 500全量故障**：3/3会话全部500错误
4. **2b补救**：2b-1重置3个受影响会话(notes='Reset: xf-yun 500 error caused 0 extraction')，2b-2不触发

## 关键数据
- RC队列: 41个(本轮-3+3=41)
- UNPROCESSED: 3个(本轮+3个被2b-1重置的xf-yun 500会话)
- truly_missed: 41
- drift=-2 ✅ | 重复率0.8% ✅

## 新发现：xf-yun 500重置死锁

**现象**：xf-yun 500全量故障时，2b-1的`WHERE notes IS NULL`条件导致本轮新重置的会话在下轮pre-scan中不会被再次重置（因为notes已有值），形成"死锁会话"堆积在UNPROCESSED中无法回到RC队列。

**原因**：2b-1条件`WHERE notes IS NULL`本意是避免重复重置已确认的反复0提取会话，但xf-yun 500导致的重置会话notes='Reset: xf-yun 500 error caused 0 extraction'不符合反复0提取模式，却同样被挡在重置门外。

**会话流转**：
```
UNPROCESSED → pre-scan → RC → realtime → 500错误 → 2b-1重置 → UNPROCESSED(带notes)
                                                      ↑
next pre-scan: notes IS NULL? NO → 不重置 → 会话永久卡在UNPROCESSED
```

**修复方向**：
1. 2b-1改为基于`last_processed_at`判断（重置本轮内处理的会话，与是否已有notes无关）
2. 或在pre-scan中检测xf-yun 500模式，对相关会话跳过UNPROCESSED→RC救援，避免循环
3. 见上方SKILL.md pitfall "xfyun 500重置与pre-scan UNPROCESSED救援的竞争条件"

## 健康状态
- 🔴 xf-yun全量500故障
- ✅ 铁律遵守
- ⚠️ truly_missed=41，RC=41，3个UNPROCESSED死锁会话
- ✅ drift=-2 | 重复率0.8%
