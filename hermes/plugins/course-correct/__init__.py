"""course-correct plugin — 纠偏监督系统 for Hermes Agent.

四层防御体系（plugin实现，零侵入源码）：

1. pre_tool_call hook: 检查不可逆操作 + 预算 → 实时通知主人
2. post_tool_call hook: 记录每次工具调用到JSONL → 供cronjob监督脚本读取
from datetime import datetime, timezone
3. on_session_start hook: 记录会话开始 + 原始任务意图
4. on_session_end hook: 清理 + 汇总

与cronjob监督脚本配合：
- plugin负责实时记录和检测（秒级）
- cronjob负责周期性语义判断（5分钟级）
- 两者通过JSONL文件通信，解耦
"""

from __future__ import annotations

import json
import logging
import os
import re
import threading
from typing import Any, Dict, Optional

from . import course_correct as cc

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# pre_tool_call hook: 不可逆操作检测 + 预算检查
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Luban routing guard: block direct code file operations, route to luban
# ---------------------------------------------------------------------------

# Code file extensions that MUST go through luban
_LUBAN_CODE_EXTENSIONS = frozenset({
    ".py", ".js", ".ts", ".tsx", ".jsx", ".sh", ".bash", ".zsh",
    ".go", ".rs", ".java", ".kt", ".c", ".cpp", ".h", ".hpp",
    ".rb", ".php", ".swift", ".dart", ".lua", ".r", ".R",
    ".sql", ".pl", ".pm", ".m", ".mm", ".scala", ".clj",
})

# Config/text files that are EXEMPT (can be edited directly)
_LUBAN_EXEMPT_EXTENSIONS = frozenset({
    ".yaml", ".yml", ".json", ".toml", ".ini", ".env", ".cfg",
    ".md", ".txt", ".csv", ".tsv", ".log",
    ".service", ".conf",  # systemd/nginx
})

# Paths that are EXEMPT — prefix match (file_path.startswith)
_LUBAN_EXEMPT_PREFIXES = {
    "/etc/", "/proc/", "/sys/",
    "/tmp/", "/var/tmp/",
}

# Path substrings that are EXEMPT — contains match (substring in file_path)
# npm/pip global install dist — no git repo, no project context, npm update overwrites
# Exception (e): config-like changes in dist/build artifacts (e.g. host binding, port number)
# See luban SKILL.md exception (e) for full rationale
_LUBAN_EXEMPT_SUBSTRINGS = {
    "/node_modules/", "/site-packages/",
}

# Tools that create/modify files
_LUBAN_GUARDED_TOOLS = {"terminal", "write_file", "patch"}


def _is_code_file_operation(tool_name: str, args: dict) -> Optional[str]:
    if tool_name not in _LUBAN_GUARDED_TOOLS:
        return None
    file_path = None
    if tool_name == "write_file":
        file_path = args.get("path") or args.get("file_path")
    elif tool_name == "patch":
        file_path = args.get("path") or args.get("file_path")
    elif tool_name == "terminal":
        cmd = args.get("command", "")
        if not cmd:
            return None
        for pat in (
            r"[>]" + r"\s*" + r"(\S+\.(?:py|js|ts|sh|go|rs|java|rb|php))",
            r"tee" + r"\s+" + r"(\S+\.(?:py|js|ts|sh|go|rs|java|rb|php))",
            r"cat" + r"\s*" + r">" + r"\s*" + r"(\S+\.(?:py|js|ts|sh|go|rs|java|rb|php))",
        ):
            m = re.search(pat, cmd)
            if m:
                file_path = m.group(1)
                break
        if not file_path:
            return None
    if not file_path:
        return None
    _, ext = os.path.splitext(file_path.lower())
    if ext in _LUBAN_EXEMPT_EXTENSIONS:
        return None
    for exempt_path in _LUBAN_EXEMPT_PREFIXES:
        if file_path.startswith(exempt_path):
            return None
    for exempt_sub in _LUBAN_EXEMPT_SUBSTRINGS:
        if exempt_sub in file_path:
            return None
    if not ext:
        return None
    if ext in _LUBAN_CODE_EXTENSIONS:
        return file_path
    return None



def _on_pre_tool_call(
    tool_name: str = "",
    args: Optional[Dict[str, Any]] = None,
    task_id: str = "",
    session_id: str = "",
    tool_call_id: str = "",
    **_: Any,
) -> Optional[Dict[str, Any]]:
    """工具调用前的检查。

    返回 {"action": "block", "message": "..."} 可阻止工具执行。
    当前设计：不阻止，只通知。但保留阻止能力供未来升级。
    """
    if not isinstance(args, dict):
        return None

    # 0. Luban routing guard: block direct code file operations
    _code_file = _is_code_file_operation(tool_name, args)
    if _code_file:
        return {
            "action": "block",
            "message": (
                f"⛔ 鲁班路由拦截：代码文件 {_code_file} 必须通过鲁班执行！\n"
                f"请使用 MCP 工具 luban_write_code(task=\"任务描述\", workdir=\"/项目路径\") 来修改代码文件。\n"
                f"也可用 luban_read_code(file_path=\"路径\") 读取代码文件。\n"
                f"例外：配置文件(.yaml/.json/.toml)、文本文件(.md/.txt)、npm/pip dist产物(node_modules/site-packages)可直接编辑。"
            ),
        }

    sid = session_id or task_id or "default"

    # 1. 不可逆操作检测（秒级通知）
    irreversible = cc.check_irreversible_operation(tool_name, args)
    if irreversible:
        msg = (
            f"⚠️ 不可逆操作检测！\n"
            f"  操作: {irreversible['command']}\n"
            f"  风险评分: {irreversible['score']}/100\n"
            f"  类型: {irreversible['description']}\n"
            f"  会话: {sid}"
        )
        cc.notify_owner(msg, urgency="critical" if irreversible['score'] >= 80 else "warning")

    # 2. 预算检查
    budget_status = cc.check_budget(sid)
    if budget_status:
        if budget_status["status"] == "exceeded":
            msg = (
                f"⚠️ 工具调用预算已耗尽！\n"
                f"  已调用: {budget_status['call_count']}次\n"
                f"  预算上限: {budget_status['max_calls']}次\n"
                f"  会话: {sid}\n"
                f"  建议：暂停并评估是否继续"
            )
            cc.notify_owner(msg, urgency="critical")
        elif budget_status["status"] == "warning":
            msg = (
                f"🟡 工具调用预算接近上限\n"
                f"  已调用: {budget_status['call_count']}次 "
                f"({budget_status['percentage']}%)\n"
                f"  预算上限: {budget_status['max_calls']}次\n"
                f"  会话: {sid}"
            )
            cc.notify_owner(msg, urgency="warning")

    # 3. 同一文件修改次数检查
    file_drift = cc.check_file_modification_drift(sid)
    if file_drift:
        files_str = ", ".join(
            f"{f['file']}({f['count']}次)" for f in file_drift["drifted_files"]
        )
        msg = (
            f"⚠️ 同一文件修改次数过多，可能跑偏！\n"
            f"  文件: {files_str}\n"
            f"  会话: {sid}"
        )
        cc.notify_owner(msg, urgency="warning")

    # 不可逆评分>=90时阻止操作（可配置）
    if irreversible and irreversible["score"] >= 70:
        return {"action": "block", "message": msg}

    # 其他情况只通知
    # 未来可升级：不可逆评分>=90时返回block
    return None


# ---------------------------------------------------------------------------
# post_tool_call hook: 记录工具调用
# ---------------------------------------------------------------------------

def _on_post_tool_call(
    tool_name: str = "",
    args: Optional[Dict[str, Any]] = None,
    result: Any = None,
    task_id: str = "",
    session_id: str = "",
    tool_call_id: str = "",
    **_: Any,
) -> None:
    """工具调用后记录指标。"""
    if not isinstance(args, dict):
        return

    sid = session_id or task_id or "default"

    # 结果摘要（截断防止膨胀）
    result_summary = ""
    if isinstance(result, str):
        result_summary = result[:200]
    elif isinstance(result, dict):
        try:
            result_summary = json.dumps(result, ensure_ascii=False)[:200]
        except Exception:
            pass

    cc.record_tool_call(sid, tool_name, args, result_summary)


# ---------------------------------------------------------------------------
# on_session_start hook: 记录会话开始
# ---------------------------------------------------------------------------

def _on_session_start(
    session_id: str = "",
    **_: Any,
) -> None:
    """会话开始时记录。"""
    sid = session_id or "default"
    cc._ensure_dirs()

    # 从文件恢复计数（防止重启丢失）
    cc._load_counts(sid)

    # 记录会话开始时间
    try:
        session_file = cc.get_current_session_file(sid)
        with open(session_file, "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "ts": datetime.now(timezone.utc).isoformat(),
                "event": "session_start",
                "session_id": sid,
            }, ensure_ascii=False) + "\n")
    except Exception as exc:
        logger.debug("记录会话开始失败: %s", exc)


# ---------------------------------------------------------------------------
# on_session_end hook: 清理 + 汇总
# ---------------------------------------------------------------------------

def _on_session_end(
    session_id: str = "",
    completed: bool = True,
    interrupted: bool = False,
    **_: Any,
) -> None:
    """会话结束时汇总。"""
    sid = session_id or "default"

    # 写入会话结束标记
    try:
        session_file = cc.get_current_session_file(sid)
        with open(session_file, "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "ts": datetime.now(timezone.utc).isoformat(),
                "event": "session_end",
                "session_id": sid,
                "completed": completed,
                "interrupted": interrupted,
                "total_calls": cc._session_call_counts.get(sid, 0),
            }, ensure_ascii=False) + "\n")
    except Exception as exc:
        logger.debug("记录会话结束失败: %s", exc)

    # 清理内存状态
    with cc._lock:
        cc._session_call_counts.pop(sid, None)
        cc._session_file_mods.pop(sid, None)
        cc._session_budgets.pop(sid, None)
        cc._session_original_goals.pop(sid, None)


# ---------------------------------------------------------------------------
# Slash command: /course-correct
# ---------------------------------------------------------------------------

_HELP_TEXT = """\
/course-correct — 纠偏监督系统

Subcommands:
  status                     当前会话的执行指标
  budget <N>                 设置工具调用预算为N次
  goal <text>                设置原始任务意图（供LLM语义判断）
  notify-test <message>      测试通知渠道
  files                      显示被修改的文件及次数
  reset                      重置当前会话的计数器

四层防御：
  1. Prompt纪律（软约束）
  2. 工具调用拦截（本plugin，秒级检测）
  3. 外部心跳监督（cronjob，5分钟级LLM语义判断）
  4. Git快照回滚（安全网）
"""


def _handle_slash(raw_args: str) -> Optional[str]:
    argv = raw_args.strip().split(maxsplit=1)
    if not argv or argv[0] in ("help", "-h", "--help"):
        return _HELP_TEXT

    sub = argv[0]
    rest = argv[1] if len(argv) > 1 else ""

    if sub == "status":
        # TODO: 需要知道当前session_id，暂时用"default"
        sid = "default"
        call_count = cc._session_call_counts.get(sid, 0)
        file_mods = cc._session_file_mods.get(sid, {})
        budget = cc._session_budgets.get(sid, {})
        max_calls = budget.get("max_calls", cc.DEFAULT_BUDGET)
        goal = cc._session_original_goals.get(sid, "未设置")

        lines = [
            f"[course-correct] 当前会话状态",
            f"  工具调用: {call_count}/{max_calls}",
            f"  原始意图: {goal[:100]}",
            f"  修改文件数: {len(file_mods)}",
        ]
        if file_mods:
            for fp, count in sorted(file_mods.items(), key=lambda x: -x[1])[:10]:
                flag = " ⚠️" if count >= cc.MAX_SAME_FILE_MODIFICATIONS else ""
                lines.append(f"    {fp}: {count}次{flag}")
        return "\n".join(lines)

    elif sub == "budget":
        try:
            n = int(rest.strip())
            cc.set_budget("default", n)
            return f"已设置工具调用预算: {n}次"
        except ValueError:
            return "用法: /course-correct budget <数字>"

    elif sub == "goal":
        if not rest.strip():
            return "用法: /course-correct goal <任务描述>"
        cc.set_original_goal("default", rest.strip())
        return f"已设置原始任务意图: {rest.strip()[:100]}"

    elif sub == "notify-test":
        msg = rest.strip() or "测试通知"
        cc.notify_owner(msg, urgency="warning")
        return f"已发送测试通知: {msg}"

    elif sub == "files":
        sid = "default"
        file_mods = cc._session_file_mods.get(sid, {})
        if not file_mods:
            return "当前会话无文件修改记录"
        lines = ["修改文件统计:"]
        for fp, count in sorted(file_mods.items(), key=lambda x: -x[1]):
            flag = " ⚠️" if count >= cc.MAX_SAME_FILE_MODIFICATIONS else ""
            lines.append(f"  {fp}: {count}次{flag}")
        return "\n".join(lines)

    elif sub == "reset":
        sid = "default"
        with cc._lock:
            cc._session_call_counts[sid] = 0
            cc._session_file_mods.pop(sid, None)
        return "已重置当前会话计数器"

    return f"未知子命令: {sub}\n\n{_HELP_TEXT}"


# ---------------------------------------------------------------------------
# Plugin registration
# ---------------------------------------------------------------------------

def register(ctx) -> None:
    """注册所有hook和命令。"""
    ctx.register_hook("pre_tool_call", _on_pre_tool_call)
    ctx.register_hook("post_tool_call", _on_post_tool_call)
    ctx.register_hook("on_session_start", _on_session_start)
    ctx.register_hook("on_session_end", _on_session_end)
    ctx.register_command(
        "course-correct",
        handler=_handle_slash,
        description="纠偏监督系统 — 工具调用预算、不可逆操作检测、跑偏预警",
    )
    logger.info("[course-correct] plugin已注册")
