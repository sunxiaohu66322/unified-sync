"""
Phoenix Full Plugin for Hermes — V5
====================================
通过Hermes的plugin hook系统接入Phoenix全部能力，零侵入Hermes代码。

V5修复：对齐Hermes实际传递的hook参数，解决"注册了但从未触发"的问题。

Hermes实际hook调用参数：
  pre_llm_call:       session_id, user_message, conversation_history, is_first_turn, model, platform, sender_id
  post_llm_call:      session_id, user_message, assistant_response, conversation_history, model, platform
  pre_api_request:    task_id, session_id, platform, model, provider, base_url, api_mode, api_call_count, message_count, tool_count, approx_input_tokens, request_char_count, max_tokens
  post_api_request:   task_id, session_id, platform, model, provider, base_url, api_mode, api_call_count, api_duration, finish_reason, message_count, response_model, usage, assistant_content_chars, assistant_tool_call_count
  on_session_start:   session_id, model, platform
  on_session_end:     session_id, completed, interrupted, model, platform
  on_session_finalize:session_id, platform
  on_session_reset:   session_id
  pre_gateway_dispatch: event, gateway, session_store
"""
import os
import sys
import time
import json
import logging
import threading
from pathlib import Path

logger = logging.getLogger("hermes.plugin.phoenix_full")

# Phoenix路径
HERMES_HOME = Path(os.environ.get("HERMES_HOME", Path.home() / ".hermes"))
PHOENIX_DIR = HERMES_HOME / "phoenix"
# 需要HERMES_HOME在sys.path中，才能 from phoenix.integration.xxx import ...
# 注意：不能同时加PHOENIX_DIR到sys.path，否则phoenix.py会遮蔽phoenix/包
# 导致 from phoenix.xxx import ... 报 "phoenix is not a package"
# 只需HERMES_HOME即可，phoenix/作为包被Python正确识别
_p = str(HERMES_HOME)
if Path(_p).exists() and _p not in sys.path:
    sys.path.insert(0, _p)

# 懒加载Phoenix实例
_phoenix = None
_phoenix_lock = threading.Lock()

# 缓存当前会话的user_message，供pre_api_request使用
# 因为pre_api_request不传user_message，但pre_llm_call传了
_current_session_message = {}


def _get_phoenix():
    """延迟加载Phoenix实例（线程安全）"""
    global _phoenix
    if _phoenix is not None:
        return _phoenix if _phoenix is not False else None
    with _phoenix_lock:
        if _phoenix is not None:
            return _phoenix if _phoenix is not False else None
        try:
            from phoenix import Phoenix
            _phoenix = Phoenix()
            logger.info("[phoenix_full] Phoenix loaded successfully")
            return _phoenix
        except Exception as e:
            logger.warning("[phoenix_full] Phoenix load failed: %s", e)
            _phoenix = False
            return None


def register(manager):
    """Plugin注册入口 — 注册所有hook"""
    # 核心hook：pre_llm_call有user_message，是路由+记忆提取的最佳位置
    manager.register_hook("pre_llm_call", _on_pre_llm_call)
    manager.register_hook("post_llm_call", _on_post_llm_call)
    # API级hook：用于token追踪+进化引擎+错误处理
    manager.register_hook("pre_api_request", _on_pre_api_request)
    manager.register_hook("post_api_request", _on_post_api_request)
    # 会话生命周期
    manager.register_hook("on_session_start", _on_session_start)
    manager.register_hook("on_session_end", _on_session_end)
    manager.register_hook("on_session_finalize", _on_session_finalize)
    manager.register_hook("on_session_reset", _on_session_reset)
    # Gateway分发前（仅gateway模式触发）
    manager.register_hook("pre_gateway_dispatch", _on_pre_gateway_dispatch)
    logger.info("[phoenix_full] 9 hooks registered (V5 parameter-aligned)")


def _on_pre_llm_call(**kwargs):
    """
    LLM调用前：路由决策 + 记忆注入 + 记忆提取
    这是核心hook，Hermes传了user_message和conversation_history
    """
    px = _get_phoenix()
    if not px:
        return None

    session_id = kwargs.get("session_id", "")
    user_message = kwargs.get("user_message", "")
    model = kwargs.get("model", "")
    is_first_turn = kwargs.get("is_first_turn", True)

    # 缓存当前消息供pre_api_request使用
    if session_id:
        _current_session_message[session_id] = user_message

    context_parts = []

    _route_model = None  # 路由决策的model覆盖

    try:
        # ★ 子agent豁免：delegation子agent已有自己的model配置，不做路由覆盖
        # 检测方式：子agent的model与主agent的daily_model不同，且匹配delegation.model
        _is_subagent = False
        try:
            if not hasattr(_on_pre_llm_call, '_delegation_model'):
                import yaml
                from pathlib import Path
                _cfg_path = Path.home() / ".hermes" / "config.yaml"
                if _cfg_path.exists():
                    with open(_cfg_path) as _f:
                        _cfg = yaml.safe_load(_f) or {}
                    _on_pre_llm_call._delegation_model = str((_cfg.get("delegation") or {}).get("model", "")).strip()
                else:
                    _on_pre_llm_call._delegation_model = ""
            _del_model = _on_pre_llm_call._delegation_model
            if _del_model and model and _del_model in model:
                _is_subagent = True
                logger.info("[phoenix_full] subagent detected (model=%s matches delegation config), skipping route override", model)
        except Exception:
            pass

        # 1. 路由决策（仅首轮，子agent跳过）
        if is_first_turn and user_message and not _is_subagent:
            decision = px.route(user_message)
            if decision:
                logger.info("[phoenix_full] route: task_type=%s, model=%s, reason=%s",
                            decision.task_type, decision.model, decision.reason)
                # 路由决策返回model覆盖（Hermes pre_llm_call支持model字段）
                if decision.model and decision.model != model:
                    context_parts.append(f"[Phoenix路由] 推荐模型: {decision.model} (原因: {decision.reason})")
                    _route_model = decision.model

        # 2. 记忆提取 + 注入上下文
        if user_message:
            try:
                from phoenix.integration.memory_auto import phoenix_memory
                mem_context = phoenix_memory.get_context_for_prompt()
                if mem_context:
                    context_parts.append("## Phoenix相关记忆\n" + "\n".join(
                        f"- {m}" for m in mem_context[:5]
                    ))
                    logger.debug("[phoenix_full] memory injected: %d items", len(mem_context))
            except Exception as e:
                logger.debug("[phoenix_full] memory extraction failed: %s", e)

        # 3. 知识图谱查询
        if user_message:
            try:
                from phoenix.memory.unified_memory import self_wiring_kg
                kg_context = self_wiring_kg.query(user_message)
                if kg_context:
                    context_parts.append("## 知识图谱\n" + str(kg_context)[:200])
            except Exception as e:
                logger.debug("[phoenix_full] KG query failed: %s", e)

        # 4. 深度压缩检查（4层保护：配置开关 + 轻量预检 + 压缩率>20%才用 + 异常兜底）
        conversation_history = kwargs.get("conversation_history", [])
        if (conversation_history
                and px.config.get("executor.deep_compact.enabled", False)
                and px.deep_compactor):
            try:
                if px.deep_compactor.should_compress(conversation_history):
                    logger.info("[phoenix_full] deep compression triggered: %d messages", len(conversation_history))
                    # 注意：深度压缩修改messages列表，但plugin hook不能直接修改
                    # 只记录日志，实际压缩需要Hermes核心支持
                    # TODO: 等Hermes支持compressed_messages hook返回值后启用
                    logger.debug("[phoenix_full] deep compression: would compress but hook cannot modify messages yet")
            except Exception as e:
                logger.debug("[phoenix_full] deep compression check failed: %s", e)

    except Exception as e:
        logger.debug("[phoenix_full] pre_llm_call error: %s", e)

    result = {}
    if context_parts:
        result["context"] = "\n\n".join(context_parts)
    # 路由决策的model覆盖
    if _route_model:
        result["model"] = _route_model
        logger.info("[phoenix_full] returning model override: %s", _route_model)
    return result if result else None


def _on_post_llm_call(**kwargs):
    """
    LLM调用后：记忆学习 + 日记
    Hermes传了user_message和assistant_response
    """
    px = _get_phoenix()
    if not px:
        return

    session_id = kwargs.get("session_id", "")
    user_message = kwargs.get("user_message", "")
    assistant_response = kwargs.get("assistant_response", "")
    model = kwargs.get("model", "")

    try:
        # 1. 自动记忆学习
        if user_message and assistant_response:
            try:
                from phoenix.integration.memory_auto import phoenix_memory
                phoenix_memory.on_message(
                    user_message=user_message,
                    ai_response=assistant_response,
                )
                logger.debug("[phoenix_full] memory learned from exchange")
            except Exception as e:
                logger.debug("[phoenix_full] memory learning failed: %s", e)

        # 2. 知识图谱更新
        if user_message:
            try:
                from phoenix.memory.unified_memory import self_wiring_kg
                self_wiring_kg.wire(user_message)
            except Exception as e:
                logger.debug("[phoenix_full] KG wire failed: %s", e)

        # 3. 写日记
        try:
            from phoenix.integration.memory_auto import phoenix_memory
            phoenix_memory._write_diary(
                "llm_call",
                user_message[:100] if user_message else "",
                model=model,
                task_type="chat",
            )
        except Exception as e:
            logger.debug("[phoenix_full] diary write failed: %s", e)

    except Exception as e:
        logger.debug("[phoenix_full] post_llm_call error: %s", e)


def _on_pre_api_request(**kwargs):
    """
    API请求前：token预算检查
    注意：Hermes不传user_message，用缓存的session消息做路由
    """
    px = _get_phoenix()
    if not px:
        return None

    session_id = kwargs.get("session_id", "")
    model = kwargs.get("model", "")
    approx_tokens = kwargs.get("approx_input_tokens", 0)

    try:
        # 深度压缩检查 — deep_compactor.should_compress expects messages list, not token count
        # We skip this here since pre_api_request doesn't have conversation_history
        # Deep compression is better handled in pre_llm_call where we have the messages
        pass

        # 大神模式检查（高token消耗时触发）
        if px.god_mode and approx_tokens > 50000:
            logger.info("[phoenix_full] high token usage: %d, god_mode available", approx_tokens)

    except Exception as e:
        logger.debug("[phoenix_full] pre_api_request error: %s", e)

    return None


def _on_post_api_request(**kwargs):
    """
    API请求后：进化引擎记录 + token追踪 + 错误处理
    Hermes传了api_duration, usage, finish_reason等
    """
    px = _get_phoenix()
    if not px:
        return

    try:
        model = kwargs.get("model", "")
        provider = kwargs.get("provider", "")
        api_duration = kwargs.get("api_duration", 0)
        finish_reason = kwargs.get("finish_reason", "")
        usage = kwargs.get("usage") or {}
        session_id = kwargs.get("session_id", "")

        # 1. 进化引擎：记录模型性能
        try:
            prompt_tokens = usage.get("prompt_tokens", 0) if isinstance(usage, dict) else 0
            completion_tokens = usage.get("completion_tokens", 0) if isinstance(usage, dict) else 0
            total_tokens = prompt_tokens + completion_tokens

            # 估算成本（简化版）
            cost = 0.0
            if total_tokens > 0:
                # 粗略估算：$0.01/1K tokens
                cost = total_tokens / 1000 * 0.01

            px.evolution.record_model_performance(
                model=f"{provider}/{model}" if provider else model,
                task_type="chat",
                latency=api_duration or 0,
                cost=cost,
                success=(finish_reason != "error"),
            )
            logger.debug("[phoenix_full] evolution recorded: model=%s, latency=%.1fs, tokens=%d",
                         model, api_duration or 0, total_tokens)
        except Exception as e:
            logger.debug("[phoenix_full] evolution record failed: %s", e)

        # 2. Token追踪
        try:
            if px.token_tracker and usage:
                px.token_tracker.record(
                    model=model,
                    input_tokens=prompt_tokens,
                    output_tokens=completion_tokens,
                )
        except Exception as e:
            logger.debug("[phoenix_full] token tracking failed: %s", e)

        # 3. 错误处理
        if finish_reason == "error" or finish_reason == "length":
            error_msg = f"API error: finish_reason={finish_reason}, model={model}"
            try:
                result = px.check_and_handle_error(error_msg, {
                    "model": model,
                    "provider": provider,
                    "finish_reason": finish_reason,
                })
                if result.get("handled"):
                    logger.info("[phoenix_full] error handled: %s", result.get("action"))
                else:
                    logger.info("[phoenix_full] error not auto-handled: %s", result.get("action"))
            except Exception as e:
                logger.debug("[phoenix_full] error handling failed: %s", e)

    except Exception as e:
        logger.debug("[phoenix_full] post_api_request error: %s", e)


def _on_session_start(**kwargs):
    """会话开始：恢复状态 + 指纹检测"""
    px = _get_phoenix()
    if not px:
        return
    session_id = kwargs.get("session_id", "unknown")
    model = kwargs.get("model", "")
    logger.info("[phoenix_full] session started: %s, model=%s", session_id, model)

    # 指纹检测（检查Hermes版本变化）
    try:
        from phoenix.core.state import AppStateManager
        # Phoenix的state manager会自动检测版本变化
    except Exception:
        pass


def _on_session_end(**kwargs):
    """会话结束：保存状态"""
    px = _get_phoenix()
    if not px:
        return
    session_id = kwargs.get("session_id", "")
    completed = kwargs.get("completed", False)
    interrupted = kwargs.get("interrupted", False)

    # 清理缓存
    if session_id in _current_session_message:
        del _current_session_message[session_id]

    logger.info("[phoenix_full] session ended: %s, completed=%s, interrupted=%s",
                session_id, completed, interrupted)


def _on_session_finalize(**kwargs):
    """会话定稿：进化 + 持久化记忆 + 日记"""
    px = _get_phoenix()
    if not px:
        return
    try:
        # 1. 进化检查
        px.evolve()
        logger.info("[phoenix_full] evolution check done")

        # 2. 持久化session记忆
        try:
            from phoenix.memory.unified_memory import session_memory
            persistent = session_memory.extract_persistent()
            if persistent:
                for item in persistent:
                    px.memory_system._add_fact(
                        px.memory_system._make_fact(
                            item.get("content", ""),
                            item.get("category", "context"),
                            item.get("importance", 5),
                        )
                    )
                logger.info("[phoenix_full] %d memories persisted", len(persistent))
        except Exception as e:
            logger.debug("[phoenix_full] session persist failed: %s", e)

        # 3. 写日记
        try:
            from phoenix.integration.memory_auto import phoenix_memory
            phoenix_memory._write_diary(
                "session_finalize",
                f"session_id={kwargs.get('session_id', '')}",
                model="",
                task_type="system",
            )
        except Exception as e:
            logger.debug("[phoenix_full] diary write failed: %s", e)

        # 4. 垃圾回收
        try:
            px.garbage_collect()
        except Exception as e:
            logger.debug("[phoenix_full] GC failed: %s", e)

    except Exception as e:
        logger.debug("[phoenix_full] session_finalize error: %s", e)


def _on_session_reset(**kwargs):
    """会话重置：清理临时状态"""
    session_id = kwargs.get("session_id", "")
    if session_id in _current_session_message:
        del _current_session_message[session_id]


def _on_pre_gateway_dispatch(**kwargs):
    """Gateway分发前：消息预处理 + 记忆提取（仅gateway模式）"""
    px = _get_phoenix()
    if not px:
        return

    try:
        event = kwargs.get("event")
        message_text = ""
        if event and hasattr(event, "text"):
            message_text = event.text

        if not message_text:
            return

        # 1. 记忆提取
        try:
            from phoenix.integration.memory_auto import phoenix_memory
            phoenix_memory.on_message(user_message=message_text)
        except Exception as e:
            logger.debug("[phoenix_full] memory_auto failed: %s", e)

        # 2. 知识图谱更新
        try:
            from phoenix.memory.unified_memory import self_wiring_kg
            self_wiring_kg.wire(message_text)
        except Exception as e:
            logger.debug("[phoenix_full] KG wire failed: %s", e)

    except Exception as e:
        logger.debug("[phoenix_full] pre_gateway_dispatch error: %s", e)
