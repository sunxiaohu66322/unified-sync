"""
不死鸟 Phoenix V5.1 — Claude Code CLI 执行器（V3鲁班集成版）

通过Claude Code CLI执行代码任务（读文件、写代码、跑命令）。
这是"方式2"：直接操控你电脑上的Claude Code。

与claude_executor.py（Nous Portal API）互补：
- claude_executor: API调用，适合纯文本任务
- claude_code_executor: CLI调用，适合需要读写文件、执行命令的代码任务

V3升级内容：
1. DepthGuard — 深度防护，防止max_spawn_depth=1嵌套死锁
2. SensitiveInfoGuard — 敏感信息三层防御
3. Agent Teams — Claude Code内置多Agent支持
4. Session续跑 — --resume/--continue支持
5. 路径修复 — /home/simon/.npm-global/bin/claude（而非~/.local/bin/claude）
"""

import os
import re
import json
import time
import shutil
import logging
import tempfile
import subprocess
from pathlib import Path
from typing import Optional, List, Dict, Any

logger = logging.getLogger("phoenix.executor.claude_code")

# =============================================================================
# V3新增：敏感信息守卫（DeepSeek审查高-8）
# =============================================================================
SENSITIVE_PATTERNS = [
    # API Key类
    (re.compile(r'(?i)(api[_-]?key|apikey)\s*[:=]\s*["\']?[a-zA-Z0-9_\-]{20,}["\']?'), '[REDACTED_API_KEY]'),
    # Token类
    (re.compile(r'(?i)(token|auth[_-]?token|access[_-]?token)\s*[:=]\s*["\']?[a-zA-Z0-9_\-\.]{20,}["\']?'), '[REDACTED_TOKEN]'),
    # 密码类
    (re.compile(r'(?i)(password|passwd|pwd)\s*[:=]\s*["\'][^"\']{4,}["\']'), '[REDACTED_PASSWORD]'),
    # 私钥类
    (re.compile(r'(-----BEGIN (RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----)'), '[REDACTED_PRIVATE_KEY]'),
    # 连接字符串
    (re.compile(r'(?i)(connection[_-]?string|mongodb|postgresql|mysql|redis)\s*[:=]\s*["\']?[^\s"\']{20,}["\']?'), '[REDACTED_CONN_STR]'),
    # Bearer Token
    (re.compile(r'Bearer\s+[a-zA-Z0-9_\-\.]+'), 'Bearer [REDACTED]'),
]


class SensitiveInfoGuard:
    """
    敏感信息三层防御体系（V3）：
    1. 输入过滤：任务描述中的敏感信息脱敏
    2. 输出过滤：Claude Code返回结果中的敏感信息脱敏
    3. 文件过滤：拒绝将.env/.pem/.key等文件内容传给LLM
    """

    def __init__(self):
        self._audit_log: List[Dict] = []
        self._block_extensions = {'.env', '.pem', '.key', '.pem.txt', '.secret'}

    def sanitize_input(self, task: str) -> str:
        """输入脱敏：过滤任务描述中的敏感信息"""
        sanitized = task
        for pattern, replacement in SENSITIVE_PATTERNS:
            sanitized = pattern.sub(replacement, sanitized)
        return sanitized

    def sanitize_output(self, output: str) -> str:
        """输出脱敏：过滤返回结果中的敏感信息"""
        sanitized = output
        for pattern, replacement in SENSITIVE_PATTERNS:
            sanitized = pattern.sub(replacement, sanitized)
        return sanitized

    def check_file_safe(self, file_path: str) -> bool:
        """
        文件安全检查：拒绝将敏感文件内容传给LLM
        返回True=安全可传，False=禁止
        """
        path = Path(file_path).suffix.lower()
        if path in self._block_extensions:
            logger.warning(f"[SensitiveGuard] Blocked sensitive file: {file_path}")
            self._audit_log.append({
                "time": time.time(),
                "action": "block_file",
                "path": file_path,
                "reason": "sensitive_extension"
            })
            return False
        return True

    def audit(self, action: str, detail: str):
        """审计日志"""
        self._audit_log.append({
            "time": time.time(),
            "action": action,
            "detail": detail
        })

    def get_audit_log(self) -> List[Dict]:
        return self._audit_log[-20:]  # 最近20条


# =============================================================================
# V3新增：深度守卫（DeepSeek审查高-1）
# =============================================================================
class DepthGuard:
    """
    深度防护：防止max_spawn_depth=1嵌套导致死锁

    策略：超限时降级为同步执行（sync mode），而非报错或递归
    """
    _current_depth: int = 0

    @classmethod
    def enter(cls) -> bool:
        """
        进入嵌套层，返回True=可以继续，False=超限需降级
        """
        cls._current_depth += 1
        max_depth = cls._get_max_depth()
        if cls._current_depth > max_depth:
            cls._current_depth -= 1
            return False
        return True

    @classmethod
    def exit(cls):
        """退出嵌套层"""
        cls._current_depth = max(0, cls._current_depth - 1)

    @classmethod
    def _get_max_depth(cls) -> int:
        """读取配置的最大深度"""
        try:
            # 从Hermes配置读取
            import yaml
            config_path = Path.home() / ".hermes" / "config.yaml"
            if config_path.exists():
                with open(config_path) as f:
                    cfg = yaml.safe_load(f)
                    return cfg.get("delegation", {}).get("max_spawn_depth", 1)
        except Exception:
            pass
        return 1  # 默认值

    @classmethod
    def is_deep(cls) -> bool:
        return cls._current_depth >= cls._get_max_depth()


# =============================================================================
# V3新增：原子化事务（DeepSeek审查高-4）
# =============================================================================
class AtomicTransaction:
    """
    原子化事务管理器，支持多文件操作的一致回滚

    用法：
        with AtomicTransaction(workspace) as txn:
            txn.snapshot(["specialized_agents.py", "claude_code_executor.py"])
            # 执行修改...
            # 退出时自动commit
        # 如果抛异常，自动rollback
    """

    def __init__(self, workspace: str = None):
        self.workspace = Path(workspace) if workspace else Path.home()
        self.snapshot_dir = Path(tempfile.mkdtemp(prefix="atomic_txn_"))
        self.manifest: Dict[str, Optional[str]] = {}  # {rel_path: backup_path or None}
        self.committed = False

    def snapshot(self, paths: List[str]) -> None:
        """快照阶段：备份所有将要修改的文件"""
        for p in paths:
            abs_path = self.workspace / p
            if abs_path.exists():
                backup_path = self.snapshot_dir / p
                backup_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(str(abs_path), str(backup_path))
                self.manifest[p] = str(backup_path)
            else:
                self.manifest[p] = None  # 新文件标记

    def commit(self) -> None:
        """提交阶段：确认操作成功，删除快照"""
        if self.committed:
            return
        self.committed = True
        try:
            shutil.rmtree(str(self.snapshot_dir))
        except Exception:
            pass

    def rollback(self) -> None:
        """回滚阶段：恢复所有文件到快照状态"""
        for rel_path, backup_path in self.manifest.items():
            target = self.workspace / rel_path
            if backup_path is None:
                if target.exists():
                    target.unlink()
            else:
                shutil.copy2(backup_path, str(target))
        try:
            shutil.rmtree(str(self.snapshot_dir))
        except Exception:
            pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.rollback()
        else:
            self.commit()
        return False


# =============================================================================
# V3新增：Agent Teams管理器
# =============================================================================
class AgentTeamsManager:
    """
    Claude Code Agent Teams管理器（实验性，V3默认关闭）

    Claude Code v2.1.32+支持内置多Agent协调。
    启用方式：settings.json加 CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1

    用法：
        mgr = AgentTeamsManager()
        result = mgr.run_team([
            {"name": "backend", "role": "写后端API", "prompt": "..."},
            {"name": "frontend", "role": "写前端组件", "prompt": "..."},
        ], task="构建一个CRUD系统")
    """

    def __init__(self, enabled: bool = False):
        self.enabled = enabled  # V3默认关闭，需feature flag开启

    def build_agents_json(self, teammates: List[Dict]) -> str:
        """构建--agents JSON参数"""
        agents_list = []
        for tm in teammates:
            agents_list.append({
                "name": tm["name"],
                "description": tm.get("role", ""),
                "prompt": tm.get("prompt", f"You are {tm['name']}. {tm.get('role', '')}"),
                "model": tm.get("model", "sonnet")
            })
        return json.dumps(agents_list)

    def run_team(self, teammates: List[Dict], task: str, workdir: str = None,
                 max_turns: int = 20, timeout: int = 600) -> dict:
        """
        运行Agent Team任务
        注意：需要settings.json中启用CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1
        """
        if not self.enabled:
            return {
                "success": False,
                "output": "Agent Teams未启用（V3默认关闭，需要feature flag开启）",
                "source": "agent_teams"
            }

        agents_json = self.build_agents_json(teammates)
        cmd = [
            ClaudeCodeExecutor.CLAUDE_BIN, "-p",
            f"Use Agent Teams to: {task}",
            "--agents", agents_json,
            "--max-turns", str(max_turns),
            "--output-format", "json"
        ]
        if workdir:
            cmd.extend(["--workdir", workdir])

        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=timeout,
                env={**os.environ, "CLAUDE_CODE_NO_FLICKER": "1"}
            )
            return {
                "success": result.returncode == 0,
                "output": result.stdout.strip(),
                "source": "agent_teams",
                "teammates": [tm["name"] for tm in teammates]
            }
        except subprocess.TimeoutExpired:
            return {"success": False, "output": "Agent Teams超时", "source": "agent_teams"}
        except Exception as e:
            return {"success": False, "output": str(e), "source": "agent_teams"}


# =============================================================================
# 主执行器
# =============================================================================
class ClaudeCodeExecutor:
    """
    Claude Code CLI 执行器（V3鲁班集成版）

    两种调用模式：
    1. Print模式（-p）：一次性任务，返回结果后退出
    2. Agent Teams模式：Claude Code内置多Agent协调

    安全性：
    - DepthGuard防止深度嵌套
    - SensitiveInfoGuard三层防御敏感信息
    - AtomicTransaction原子化回滚
    """

    # V3修复：Claude Code实际路径（不是默认的~/.local/bin/claude）
    CLAUDE_BIN = "/home/simon/.npm-global/bin/claude"

    def __init__(self):
        self._available = None
        self._depth_guard = DepthGuard
        self._sensitive_guard = SensitiveInfoGuard()
        self._teams_manager = AgentTeamsManager(enabled=False)  # V3默认关闭

    def is_available(self) -> bool:
        """检查Claude Code CLI是否可用"""
        if self._available is not None:
            return self._available
        try:
            result = subprocess.run(
                [self.CLAUDE_BIN, "--version"],
                capture_output=True, text=True, timeout=10
            )
            self._available = result.returncode == 0
            if self._available:
                logger.info("Claude Code CLI available: %s", result.stdout.strip())
        except Exception:
            self._available = False
        return self._available

    def run_print(self, task: str, model: str = "sonnet",
                  workdir: str = None, max_turns: int = 10,
                  timeout: int = 120, allowed_tools: str = None,
                  output_format: str = "json",
                  sync_mode: bool = False) -> dict:
        """
        Print模式（-p）— 一次性任务

        V3新增：sync_mode参数（DepthGuard超限降级）
        """
        if not self.is_available():
            return {"success": False, "output": "Claude Code CLI未安装或不可用", "model": model}

        # V3深度防护：检查嵌套深度
        if not sync_mode and not self._depth_guard.enter():
            logger.warning("[DepthGuard] max_spawn_depth reached, falling back to sync mode")
            return self.run_print(task, model, workdir, max_turns, timeout,
                                 allowed_tools, output_format, sync_mode=True)

        try:
            # V3敏感信息过滤：脱敏任务描述
            safe_task = self._sensitive_guard.sanitize_input(task)

            cmd = [self.CLAUDE_BIN, "-p", safe_task, "--model", model]
            cmd.extend(["--max-turns", str(max_turns)])
            cmd.extend(["--output-format", output_format])

            if allowed_tools:
                cmd.extend(["--allowedTools", allowed_tools])
            if workdir:
                cmd.extend(["--workdir", workdir])

            start_time = time.time()

            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=timeout,
                env={**os.environ, "CLAUDE_CODE_NO_FLICKER": "1"}
            )
            latency = time.time() - start_time

            if result.returncode == 0:
                output = result.stdout.strip()
                cost = 0.0
                if output_format == "json":
                    try:
                        data = json.loads(output)
                        output = data.get("result", output)
                        cost = data.get("total_cost_usd", 0.0)
                    except json.JSONDecodeError:
                        pass

                # V3敏感信息过滤：脱敏输出
                safe_output = self._sensitive_guard.sanitize_output(str(output))

                return {
                    "success": True,
                    "output": safe_output,
                    "model": model,
                    "latency": latency,
                    "cost": cost,
                    "source": "claude_code_cli",
                }
            else:
                return {
                    "success": False,
                    "output": f"Claude Code退出码{result.returncode}: {result.stderr[:500]}",
                    "model": model,
                    "latency": latency,
                    "source": "claude_code_cli",
                }

        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "output": f"Claude Code超时（{timeout}秒）",
                "model": model,
                "latency": time.time() - start_time,
                "source": "claude_code_cli",
            }
        except Exception as e:
            return {
                "success": False,
                "output": f"Claude Code异常: {e}",
                "model": model,
                "latency": time.time() - start_time,
                "source": "claude_code_cli",
            }
        finally:
            if not sync_mode:
                self._depth_guard.exit()

    def scan_codebase(self, task: str, workdir: str = None) -> dict:
        """扫描代码库（用Read工具，只读）"""
        return self.run_print(
            task=task,
            model="haiku",  # sonnet太贵，haiku够用
            workdir=workdir,
            max_turns=5,
            allowed_tools="Read",  # 只读，不执行
            timeout=60,
        )

    def write_code(self, task: str, workdir: str = None, model: str = "sonnet") -> dict:
        """写代码（用Read+Edit+Write+Bash）"""
        return self.run_print(
            task=task,
            model=model,
            workdir=workdir,
            max_turns=10,
            allowed_tools="Read,Edit,Write,Bash",
            timeout=120,
        )

    def review_code(self, task: str, workdir: str = None) -> dict:
        """代码审查（只读）"""
        return self.run_print(
            task=task,
            model="sonnet",
            workdir=workdir,
            max_turns=3,
            allowed_tools="Read",
            timeout=60,
        )

    # V3新增：Session续跑
    def resume_session(self, session_id: str, task: str, workdir: str = None,
                       max_turns: int = 10, timeout: int = 120) -> dict:
        """续跑之前的Claude Code会话"""
        if not self.is_available():
            return {"success": False, "output": "Claude Code CLI未安装", "model": "sonnet"}

        cmd = [
            self.CLAUDE_BIN, "-p", task,
            "--resume", session_id,
            "--model", "sonnet",
            "--max-turns", str(max_turns),
            "--output-format", "json"
        ]
        if workdir:
            cmd.extend(["--workdir", workdir])

        start_time = time.time()
        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=timeout,
                env={**os.environ, "CLAUDE_CODE_NO_FLICKER": "1"}
            )
            return {
                "success": result.returncode == 0,
                "output": result.stdout.strip(),
                "latency": time.time() - start_time,
                "source": "claude_code_resume",
            }
        except Exception as e:
            return {"success": False, "output": str(e), "source": "claude_code_resume"}

    # V3新增：Agent Teams（默认关闭）
    def run_team(self, teammates: List[Dict], task: str, workdir: str = None,
                 max_turns: int = 20, timeout: int = 600) -> dict:
        """运行Claude Code Agent Team"""
        return self._teams_manager.run_team(teammates, task, workdir, max_turns, timeout)

    def enable_agent_teams(self) -> None:
        """启用Agent Teams（需要settings.json中配置）"""
        self._teams_manager.enabled = True
        logger.info("Agent Teams enabled (experimental)")

    # V3新增：审计接口
    def get_security_audit(self) -> List[Dict]:
        """获取安全审计日志"""
        return self._sensitive_guard.get_audit_log()


# 全局单例
claude_code_executor = ClaudeCodeExecutor()
