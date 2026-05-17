# Telegram Interrupt机制与任务中断恢复

**发现日期**：2026-05-13
**严重性**：🔴 高 — 直接导致任务丢失，主人多次抱怨

## 问题链路

```
主人在Telegram发新消息
    ↓
gateway/run.py 检测到 busy_input_mode == "interrupt"
    ↓
running_agent.interrupt(event.text)  ← 第1958行
    ↓
Agent循环被打破，当前轮次终止
    ↓
新消息启动全新AIAgent轮次
    ↓
被中断的任务进度全部丢失，无恢复机制
```

## 关键代码

### gateway/run.py
```python
# 第819行 - 默认配置
_busy_input_mode: str = "interrupt"

# 第1955-1962行 - 打断逻辑
if effective_mode == "interrupt" and running_agent and running_agent is not _AGENT_PENDING_SENTINEL:
    try:
        running_agent.interrupt(event.text)
    except Exception:
        pass
```

### run_agent.py
```python
# Agent循环中的中断检查
if self._interrupt_requested: break
```

## 可选的 busy_input_mode 值

| 模式 | 行为 | 适用场景 |
|------|------|----------|
| `interrupt` | 新消息强杀当前agent | 快速问答、闲聊 |
| `queue` | 新消息排队等当前任务完成 | 长任务、多步骤工作 |
| `steer` | 新消息注入当前对话作为引导 | 需要中途调整方向 |

## 推荐修复方案

### 方案1：改默认模式为queue（最快见效）
```yaml
# config.yaml
telegram:
  busy_input_mode: queue
```
- 优点：零代码改动，立即生效
- 缺点：紧急消息也要等当前任务完成

### 方案2：智能模式切换
- 长任务（工具调用>5次）→ 自动切queue
- 短对话（无工具调用）→ 保持interrupt
- 需要改gateway/run.py

### 方案3：中断时保存+恢复
- interrupt时触发on_session_end，保存当前任务到任务树
- 新消息到达时检查"有没有未完成任务"，有则先恢复
- 需要改task-tree-sync plugin + gateway/run.py

## 历史案例

1. **2026-05-13 鲁班SDK路由统一**：正在查守卫代码定位路由问题，主人问"进度？"触发interrupt，分析结论丢失
2. **2026-05-12 抖店客服系统**：磁盘满导致工具执行崩溃断连（不同根因但同样后果）
3. **2026-05-11 多个会话**：主人反映"做着做着就停了"

## 与CLI模式的区别

CLI模式没有interrupt机制——用户输入被prompt_toolkit阻塞，agent循环会一直跑到完或达到max_iterations。这是为什么"以前不会停"的原因。
