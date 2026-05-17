# Memory Steward 记忆管家架构设计

> 来源：2026-05-07 DeepSeek v4-pro 两轮论证，主人审核

## 核心问题

用户多窗口并行操作，Phoenix现有记忆提取只在单对话结束时触发（post_llm_call hook），导致：
1. 各窗口各记各的，缺乏全局视角，易产生矛盾记忆
2. 记忆只增不减，项目放弃后"进行中"永远存在
3. 短对话浪费token，长对话只提取一次不够
4. 之前有bug导致session persist/diary write静默失败

## 方案：流批一体 + 记忆生命周期

### 实时层（流处理，每5分钟）

- 扫描Hermes Sessions API (`http://127.0.0.1:9119/api/sessions`)
- 筛选 `is_active=False` 且本地SQLite状态为 `UNPROCESSED` 的会话
- 短对话过滤：`message_count < 5` 且 `tool_call_count == 0` → 跳过
- 长对话切片：`message_count > 30` → 只拉首尾
- 检测"否定信号"：用户说"不做了""改用X了""放弃了" → 给旧记忆打墓碑
- 写入Phoenix L0（短时记忆概要）
- 状态 → REALTIME_CAPTURED

### 批处理层（每天凌晨）

- 拉取 REALTIME_CAPTURED 状态的会话
- 同时间段多窗口打包："用户14-16点同时做了A(改bug)、B(设计存档)"
- 长对话Map-Reduce：分段提取→全局汇总去重
- 跨窗口冲突裁决：LLM根据时间线判断谁更新
- 写入Phoenix L1(事实)/L2(分类)/KG(知识图谱)/Diary
- 状态 → BATCH_DIGESTED

### 记忆生命周期状态机

```
Active(活跃) → Superseded(被取代)  [Update: 新事实覆盖旧]
Active → Deprecated(已废弃)        [Delete: 项目放弃]
Active → Suspended(休眠)           [Suspend: 暂时不相关]
Suspended → Active                 [Reactivate: 重新激活]
任何 → Archived(归档)              [冷存储]
```

**TTL策略**：
- 动态状态（"正在做X"）：48小时不提及→降级为Suspended
- 静态事实（"我叫张三"）：永久有效，但7天衰减确认
- 条件事实（"下周二休假"）：绝对时间到期→自动Deprecated

**墓碑机制**：
- 旧记忆不物理删除，打`[TOMBSTONE]`标记
- 检索时自动过滤被墓碑抵消的旧记忆
- 版本链：旧事实标记`superseded_by: mem_id_102`，保留溯源

### 历史数据冷启动

878个历史会话，每天消化50个最老的，18天完成。只提取L1/L2，不提取L0。

## 落地约束

- 全部外挂，不侵入Hermes/Phoenix源码
- Memory Steward = 独立Python服务 + SQLite状态库
- 两条Hermes cronjob：每5分钟实时扫描 + 每天凌晨批量整理
- 通过phoenix-full插件或直接操作Phoenix数据文件写入

## Sessions API 数据结构

```json
{
  "id": "mo8quavw4upr1d",
  "source": "api_server|cli|telegram",
  "model": "astron-code-latest",
  "message_count": 30,
  "tool_call_count": 13,
  "preview": "对话前60字...",
  "started_at": 1778078746.922,
  "ended_at": 1778083218.620,
  "end_reason": "cli_close|null",
  "is_active": false,
  "title": "Phoenix JSON并发写入漏洞修复"
}
```

API认证：Bearer token从dashboard页面获取 `window.__HERMES_SESSION_TOKEN__`

## 待实现

此方案尚未编码实现，需主人确认后启动开发。
