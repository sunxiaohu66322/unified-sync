# pre_llm_call Hook 架构分析

## 源码位置
`~/.hermes/hermes-agent/run_agent.py`

## 调用时机

`pre_llm_call` hook 在 **每轮LLM调用前** 都触发（10511-10560行），不是只触发一次。

```python
# 10511-10560 (简化)
_plugin_user_context = ""
try:
    from hermes_cli.plugins import invoke_hook as _invoke_hook
    _pre_results = _invoke_hook(
        "pre_llm_call",
        session_id=self.session_id,
        user_message=original_user_message,
        conversation_history=list(messages),
        is_first_turn=(not bool(conversation_history)),
        model=self.model,
        ...
    )
    _ctx_parts: list[str] = []
    for r in _pre_results:
        if isinstance(r, dict):
            if r.get("context"):
                _ctx_parts.append(str(r["context"]))
    if _ctx_parts:
        _plugin_user_context = "\n\n".join(_ctx_parts)
except Exception as exc:
    logger.warning("pre_llm_call hook failed: %s", exc)
```

## Context注入方式

注入到 **当前轮user message末尾**，不是system prompt：

```python
# 10760-10777
if idx == current_turn_user_idx and msg.get("role") == "user":
    _injections = []
    if _ext_prefetch_cache:
        _fenced = build_memory_context_block(_ext_prefetch_cache)
        if _fenced:
            _injections.append(_fenced)
    if _plugin_user_context:
        _injections.append(_plugin_user_context)
    if _injections:
        _base = api_msg.get("content", "")
        if isinstance(_base, str):
            api_msg["content"] = _base + "\n\n" + "\n\n".join(_injections)
```

关键注释（10808-10811行）：
> Plugin context from pre_llm_call hooks is injected into the user message, NOT the system prompt. This preserves the prompt cache prefix.

## 临时性

注入的context是 **临时的（ephemeral）**：
- 不持久化到session DB
- 只在API调用时追加到user message的副本
- 原始message不被修改
- 上下文压缩后可能丢失

## 对task-tree-sync plugin的影响

1. **每轮都能注入** — hook每轮调用，plugin可以每轮返回context
2. **但当前plugin自限** — `_context_injected`标志让第一轮后只每5轮注入
3. **信息丢失风险** — 上下文压缩后，之前注入的任务树信息消失
4. **改进方向** — 每轮注入极简状态（1行），而非5轮间隔注入中等长度提醒

## Hook参数

| 参数 | 类型 | 说明 |
|------|------|------|
| session_id | str | 当前会话ID |
| user_message | str | 原始用户消息 |
| conversation_history | list | 对话历史（只读副本） |
| is_first_turn | bool | 是否首轮 |
| model | str | 当前模型 |
| platform | str | 平台标识 |
| sender_id | str | 发送者ID |

## Hook返回值

| 返回类型 | 效果 |
|----------|------|
| `{"context": "..."}` | 追加到当前轮user message |
| `{"model": "..."}` | 覆盖当前模型（子agent豁免） |
| 纯字符串 | 追加到当前轮user message |
| None | 不注入 |
