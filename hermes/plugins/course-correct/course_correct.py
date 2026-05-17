"""course_correct — 纠偏监督plugin for Hermes Agent.

四层防御体系：
1. pre_tool_call hook: 检查不可逆操作 + 预算耗尽 → 通知主人
2. post_tool_call hook: 记录每次工具调用到JSONL → 供cronjob监督脚本读取
3. on_session_start hook: 记录会话开始 + 原始任务意图
4. on_session_end hook: 清理 + 汇总

设计原则：
- 不阻止操作，只通知主人（主人做最终决策）
- 实时记录到文件，供外部cronjob读取
- 零侵入Hermes源码，纯plugin实现
"""

from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import hmac
from typing import Any, Dict, List, Optional, Set

try:
    from hermes_constants import get_hermes_home
except Exception:
    def get_hermes_home() -> Path:
        val = (os.environ.get("HERMES_HOME") or "").strip()
        return Path(val).resolve() if val else (Path.home() / ".hermes").resolve()

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# 配置
# ---------------------------------------------------------------------------

# 不可逆操作模式 (Zora式Irreversibility Scoring)
IRREVERSIBLE_PATTERNS: List[tuple] = [
    # (pattern, score, description)
    (r"\brm\s+-rf\b", 95, "递归强制删除"),
    (r"\brm\s+-r\b", 85, "递归删除"),
    (r"\brm\s+-f\b", 80, "强制删除"),
    (r"\bgit\s+push\s+--force\b", 90, "强制推送"),
    (r"\bgit\s+push\s+-f\b", 90, "强制推送"),
    (r"\bdrop\s+table\b", 95, "删除数据库表"),
    (r"\btruncate\s+table\b", 85, "清空数据库表"),
    (r"\bformat\s+/fs\b", 100, "格式化磁盘"),
    (r"\btaskkill\s+/F\b", 70, "强制杀进程"),
    (r"\breg\s+delete\b", 85, "删除注册表"),
    (r"\bshutdown\b", 80, "关机"),
    (r"\breboot\b", 80, "重启"),
    (r"\bdel\s+/[sfq]\b", 80, "Windows强制删除"),
    (r"\brmdir\s+/[sfq]\b", 85, "Windows递归删除目录"),
    (r"\bsystemctl\s+(stop|disable|mask)\b", 60, "停止/禁用服务"),
    (r"\bapt\s+(remove|purge)\b", 70, "卸载软件包"),
    (r"\bpip\s+uninstall\b", 50, "卸载Python包"),
]

# 工具调用预算
DEFAULT_BUDGET = 300  # 默认最大工具调用次数（匹配max_turns=200）
BUDGET_WARNING_THRESHOLD = 0.7  # 70%时警告

# 同一文件修改次数阈值
MAX_SAME_FILE_MODIFICATIONS = 5

# HMAC签名密钥（用于JSONL防篡改）
_HMAC_KEY_FILE = get_hermes_home() / "course-correct" / ".hmac_key"


def _get_hmac_key() -> bytes:
    """获取或生成HMAC签名密钥。"""
    if _HMAC_KEY_FILE.exists():
        return _HMAC_KEY_FILE.read_bytes()
    key = os.urandom(32)
    _HMAC_KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
    _HMAC_KEY_FILE.write_bytes(key)
    # 设置权限为600（仅owner可读写）
    _HMAC_KEY_FILE.chmod(0o600)
    return key


def _sign_record(record: Dict[str, Any]) -> str:
    """对记录生成HMAC签名。"""
    key = _get_hmac_key()
    # 按key排序后序列化，确保签名确定性
    canonical = json.dumps(record, sort_keys=True, ensure_ascii=False)
    return hmac.new(key, canonical.encode("utf-8"), hashlib.sha256).hexdigest()

# ---------------------------------------------------------------------------
# 状态目录
# ---------------------------------------------------------------------------

def get_state_dir() -> Path:
    return get_hermes_home() / "course-correct"

def get_metrics_dir() -> Path:
    return get_state_dir() / "metrics"

def get_current_session_file(session_id: str) -> Path:
    return get_metrics_dir() / f"session_{session_id}.jsonl"

def get_budget_file(session_id: str) -> Path:
    return get_state_dir() / f"budget_{session_id}.json"

# ---------------------------------------------------------------------------
# 通知
# ---------------------------------------------------------------------------

def notify_owner(message: str, urgency: str = "warning") -> None:
    """多渠道通知主人。不抛异常，失败静默。"""
    # 1. Linux桌面通知
    try:
        urgency_flag = "-u critical" if urgency == "critical" else "-u normal"
        subprocess.Popen(
            f'notify-send {urgency_flag} "Hermes纠偏监督" "{message}"',
            shell=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except Exception:
        pass

    # 2. 写入通知日志（cronjob/消息平台可读取）
    try:
        notify_log = get_state_dir() / "notifications.jsonl"
        with open(notify_log, "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "ts": datetime.now(timezone.utc).isoformat(),
                "urgency": urgency,
                "message": message,
            }, ensure_ascii=False) + "\n")
    except Exception:
        pass

    # 3. Telegram远程通知（通过hermes send_message）
    try:
        import subprocess as sp
        # 写入待发送文件，由cronjob或外部脚本读取发送
        pending_dir = get_state_dir() / "pending_notifications"
        pending_dir.mkdir(parents=True, exist_ok=True)
        pending_file = pending_dir / f"notify_{int(time.time()*1000)}.json"
        with open(pending_file, "w", encoding="utf-8") as f:
            json.dump({
                "ts": datetime.now(timezone.utc).isoformat(),
                "urgency": urgency,
                "message": message,
            }, f, ensure_ascii=False)
    except Exception:
        pass

    logger.info("[course-correct] 通知: %s", message)

# ---------------------------------------------------------------------------
# 指标记录
# ---------------------------------------------------------------------------

_lock = threading.Lock()

# 当前会话的工具调用计数
_session_call_counts: Dict[str, int] = {}

# 当前会话的文件修改计数
_session_file_mods: Dict[str, Dict[str, int]] = {}

# 当前会话的预算
_session_budgets: Dict[str, Dict[str, Any]] = {}

# 当前会话的原始任务意图
_session_original_goals: Dict[str, str] = {}


def _ensure_dirs() -> None:
    get_metrics_dir().mkdir(parents=True, exist_ok=True)
    get_state_dir().mkdir(parents=True, exist_ok=True)


def record_tool_call(
    session_id: str,
    tool_name: str,
    args: Dict[str, Any],
    result_summary: str = "",
) -> None:
    """记录一次工具调用到JSONL文件。"""
    _ensure_dirs()
    sid = session_id or "default"

    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "tool": tool_name,
        "args_keys": list(args.keys()) if isinstance(args, dict) else [],
    }

    # 提取命令（terminal工具）
    if tool_name == "terminal" and isinstance(args, dict):
        cmd = args.get("command", "")
        record["command"] = cmd[:500]  # 截断防止膨胀
    elif tool_name == "write_file" and isinstance(args, dict):
        record["file_path"] = args.get("path", "")[:500]
    elif tool_name == "patch" and isinstance(args, dict):
        record["file_path"] = args.get("path", "")[:500]
    elif tool_name == "browser_navigate" and isinstance(args, dict):
        record["url"] = args.get("url", "")[:500]

    # 结果摘要
    if result_summary:
        record["result_summary"] = result_summary[:200]

    # HMAC签名防篡改（在写入前计算）
    record["signature"] = _sign_record(record)

    # 写入JSONL
    try:
        session_file = get_current_session_file(sid)
        is_new = not session_file.exists()
        with open(session_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        # 新文件设置append-only保护（防篡改）
        if is_new:
            try:
                import subprocess as sp
                sp.run(["chattr", "+a", str(session_file)],
                       stdout=sp.DEVNULL, stderr=sp.DEVNULL, timeout=2)
            except Exception:
                pass  # 非ext4或无权限时静默失败
    except Exception as exc:
        logger.debug("记录工具调用失败: %s", exc)

    # 更新内存计数
    with _lock:
        _session_call_counts[sid] = _session_call_counts.get(sid, 0) + 1

        # 文件修改计数
        file_path = record.get("file_path", "")
        if file_path:
            if sid not in _session_file_mods:
                _session_file_mods[sid] = {}
            _session_file_mods[sid][file_path] = _session_file_mods[sid].get(file_path, 0) + 1

    # 持久化计数到文件（防止重启丢失）
    _persist_counts(sid)


def check_irreversible_operation(tool_name: str, args: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """检查工具调用是否包含不可逆操作。返回匹配的模式或None。"""
    if tool_name != "terminal" or not isinstance(args, dict):
        return None

    command = args.get("command", "")
    if not isinstance(command, str):
        return None

    for pattern, score, description in IRREVERSIBLE_PATTERNS:
        if re.search(pattern, command, re.IGNORECASE):
            return {
                "pattern": pattern,
                "score": score,
                "description": description,
                "command": command[:200],
            }

    return None


def check_budget(session_id: str) -> Optional[Dict[str, Any]]:
    """检查工具调用预算。返回预算状态或None。"""
    sid = session_id or "default"
    with _lock:
        call_count = _session_call_counts.get(sid, 0)
        budget_info = _session_budgets.get(sid, {})

    max_calls = budget_info.get("max_calls", DEFAULT_BUDGET)

    if call_count >= max_calls:
        return {
            "status": "exceeded",
            "call_count": call_count,
            "max_calls": max_calls,
        }
    elif call_count >= max_calls * BUDGET_WARNING_THRESHOLD:
        return {
            "status": "warning",
            "call_count": call_count,
            "max_calls": max_calls,
            "percentage": round(call_count / max_calls * 100, 1),
        }

    return None


def check_file_modification_drift(session_id: str) -> Optional[Dict[str, Any]]:
    """检查同一文件修改次数是否超阈值。"""
    sid = session_id or "default"
    with _lock:
        file_mods = _session_file_mods.get(sid, {})

    drifted_files = []
    for file_path, count in file_mods.items():
        if count >= MAX_SAME_FILE_MODIFICATIONS:
            drifted_files.append({"file": file_path, "count": count})

    if drifted_files:
        return {"drifted_files": drifted_files}

    return None


def verify_jsonl_integrity(session_id: str) -> Dict[str, Any]:
    """验证JSONL文件的完整性（HMAC签名检查）。"""
    sid = session_id or "default"
    session_file = get_current_session_file(sid)
    if not session_file.exists():
        return {"valid": True, "records": 0, "message": "文件不存在"}

    key = _get_hmac_key()
    valid_count = 0
    invalid_count = 0
    invalid_lines = []

    try:
        with open(session_file, "r", encoding="utf-8") as f:
            for i, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    invalid_count += 1
                    invalid_lines.append(i)
                    continue

                sig = record.pop("signature", None)
                if not sig:
                    # 无签名的记录（可能是session_start等早期记录）
                    valid_count += 1
                    continue

                # 验证签名
                canonical = json.dumps(record, sort_keys=True, ensure_ascii=False)
                expected = hmac.new(key, canonical.encode("utf-8"), hashlib.sha256).hexdigest()
                if hmac.compare_digest(sig, expected):
                    valid_count += 1
                else:
                    invalid_count += 1
                    invalid_lines.append(i)
    except Exception as exc:
        return {"valid": False, "records": 0, "message": str(exc)}

    return {
        "valid": invalid_count == 0,
        "valid_records": valid_count,
        "invalid_records": invalid_count,
        "invalid_lines": invalid_lines,
    }


def _get_global_count_file() -> Path:
    """全局计数文件路径（跨session持久化）。"""
    return get_state_dir() / "global_counts.json"


def _persist_counts(session_id: str) -> None:
    """持久化当前会话的计数到全局文件（原子写入）。

    使用固定路径 global_counts.json，不基于 session_id，
    防止新session重置计数。
    """
    _ensure_dirs()
    try:
        with _lock:
            # 读取现有全局数据
            global_file = _get_global_count_file()
            existing = {}
            if global_file.exists():
                try:
                    existing = json.loads(global_file.read_text(encoding="utf-8"))
                except Exception:
                    pass

            # 合并：取每个key的最大值
            sid = session_id or "default"
            merged_call_count = max(
                existing.get("call_count", 0),
                _session_call_counts.get(sid, 0),
            )
            merged_file_mods = existing.get("file_mods", {})
            for fp, count in _session_file_mods.get(sid, {}).items():
                merged_file_mods[fp] = max(merged_file_mods.get(fp, 0), count)

            data = {
                "call_count": merged_call_count,
                "file_mods": merged_file_mods,
                "updated_at": datetime.now(timezone.utc).isoformat(),
                "last_session_id": sid,
            }

        # 原子写入：先写临时文件，再rename
        tmp_file = global_file.with_suffix(".tmp")
        with open(tmp_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        tmp_file.rename(global_file)
    except Exception as exc:
        logger.debug("持久化计数失败: %s", exc)


def _load_counts(session_id: str) -> None:
    """从全局文件恢复计数（跨session持久化）。

    读取 global_counts.json，将计数恢复到当前session，
    防止重启/新session重置预算。
    """
    sid = session_id or "default"
    global_file = _get_global_count_file()
    if not global_file.exists():
        return
    try:
        data = json.loads(global_file.read_text(encoding="utf-8"))
        with _lock:
            # 恢复到当前session（取较大值）
            saved_count = data.get("call_count", 0)
            if saved_count > _session_call_counts.get(sid, 0):
                _session_call_counts[sid] = saved_count

            saved_mods = data.get("file_mods", {})
            if saved_mods:
                if sid not in _session_file_mods:
                    _session_file_mods[sid] = {}
                for fp, count in saved_mods.items():
                    if count > _session_file_mods[sid].get(fp, 0):
                        _session_file_mods[sid][fp] = count
    except Exception as exc:
        logger.debug("恢复计数失败: %s", exc)


def set_budget(session_id: str, max_calls: int, original_goal: str = "") -> None:
    """设置会话的工具调用预算。"""
    sid = session_id or "default"
    with _lock:
        _session_budgets[sid] = {
            "max_calls": max_calls,
            "original_goal": original_goal,
            "set_at": datetime.now(timezone.utc).isoformat(),
        }

    # 持久化
    _ensure_dirs()
    try:
        budget_file = get_budget_file(sid)
        with open(budget_file, "w", encoding="utf-8") as f:
            json.dump(_session_budgets[sid], f, ensure_ascii=False, indent=2)
    except Exception as exc:
        logger.debug("保存预算失败: %s", exc)


def set_original_goal(session_id: str, goal: str) -> None:
    """记录会话的原始任务意图（供LLM语义判断用）。"""
    sid = session_id or "default"
    with _lock:
        _session_original_goals[sid] = goal

    # 持久化
    _ensure_dirs()
    try:
        goal_file = get_state_dir() / f"goal_{sid}.txt"
        with open(goal_file, "w", encoding="utf-8") as f:
            f.write(goal)
    except Exception as exc:
        logger.debug("保存原始意图失败: %s", exc)
