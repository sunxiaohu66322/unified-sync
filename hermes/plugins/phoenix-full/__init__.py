"""
Phoenix Full Plugin for Hermes — V4
====================================
通过Hermes的plugin hook系统接入Phoenix V4全部能力，零侵入Hermes代码。

职责（与phoenix_memory互补）：
  phoenix_memory: pre_llm_call / post_llm_call / on_session_end (记忆)
  phoenix_full:   pre_api_request / post_api_request / on_session_start (路由+进化+错误+token)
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
if PHOENIX_DIR.exists() and str(PHOENIX_DIR) not in sys.path:
    sys.path.insert(0, str(PHOENIX_DIR))

# 懒加载Phoenix实例
_phoenix = None
_phoenix_lock = threading.Lock()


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
            logger.info("[phoenix_full] Phoenix V4 loaded successfully")
            return _phoenix
        except Exception as e:
            logger.warning("[phoenix_full] Phoenix load failed: %s", e)
            _phoenix = False
            return None


def register(manager):
    """Plugin注册入口 — 注册所有hook"""
    manager.register_hook("pre_api_request", _on_pre_api_request)
    manager.register_hook("post_api_request", _on_post_api_request)
    manager.register_hook("on_session_start", _on_session_start)
    manager.register_hook("on_session_finalize", _on_session_finalize)
    manager.register_hook("on_session_reset", _on_session_reset)
    manager.register_hook("pre_gateway_dispatch", _on_pre_gateway_dispatch)
    logger.info("[phoenix_full] 6 hooks registered")


def _on_pre_api_request(**kwargs):
    """API调用前：路由决策"""
    px = _get_phoenix()
    if not px:
        return None
    try:
        user_message = kwargs.get("user_message", "")
        model = kwargs.get("model", "")
        if not user_message:
            return None
        decision = px.route(user_message)
        if decision and decision.model != model:
            logger.info("[phoenix_full] route: %s -> %s (reason: %s)",
                        model, decision.model, decision.reason)
            return {"model": decision.model}
    except Exception as e:
        logger.debug("[phoenix_full] pre_api_request error: %s", e)
    return None


def _on_post_api_request(**kwargs):
    """
    API调用后：记录结果到进化引擎+token追踪+错误处理
    """
    px = _get_phoenix()
    if not px:
        return

    try:
        response = kwargs.get("response", "")
        model = kwargs.get("model", "")
        task_id = kwargs.get("task_id", "")
        error = kwargs.get("error", "")
        status_code = kwargs.get("status_code")

        if error:
            # 错误处理 → ErrorProcessor 4步法
            result = px.check_and_handle_error(error, {
                "model": model,
                "task_id": task_id,
                "status_code": status_code,
            })
            if result.get("handled"):
                logger.info("[phoenix_full] error handled: %s", result.get("action"))

        # 记录成功结果到进化引擎
        if response and not error:
            latency = kwargs.get("latency", 0)
            task_type = kwargs.get("task_type", "chat")
            px.evolution.record_model_performance(
                model=model,
                task_type=task_type,
                latency=latency,
                cost=0,  # 需要从token计算
                success=True,
            )

    except Exception as e:
        logger.debug("[phoenix_full] post_api_request error: %s", e)


def _on_session_start(**kwargs):
    """会话开始：恢复状态"""
    px = _get_phoenix()
    if px:
        logger.info("[phoenix_full] session started: %s",
                     kwargs.get("session_id", "unknown"))


def _on_session_finalize(**kwargs):
    """会话定稿：记录日记"""
    px = _get_phoenix()
    if not px:
        return
    try:
        px.diary.write("session_finalize", f"session_id={kwargs.get('session_id', '')}")
    except Exception:
        pass


def _on_session_reset(**kwargs):
    """会话重置：清理临时状态"""
    pass


def _on_pre_gateway_dispatch(**kwargs):
    """Gateway分发前：消息预处理"""
    px = _get_phoenix()
    if not px:
        return
    try:
        event = kwargs.get("event")
        if event and hasattr(event, "text"):
            # 自动提取记忆
            px.extract_memory(event.text)
    except Exception:
        pass
