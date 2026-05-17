#!/usr/bin/env python3
"""
Phoenix MCP Server — 让Claude Code通过MCP协议访问Phoenix不死鸟的全部能力
=========================================================================

暴露的工具：
  phoenix_route        — 路由决策
  phoenix_memory_query — 查询记忆（facts/L2/KG）
  phoenix_memory_add   — 写入记忆
  phoenix_kg_query     — 知识图谱查询
  phoenix_kg_wire      — 知识图谱更新
  phoenix_evolution    — 进化报告
  phoenix_health       — 健康检查
  phoenix_session      — 会话记忆读写
  phoenix_context      — 获取当前上下文（用于注入system prompt）
  phoenix_execute      — 执行命令（桥接Hermes terminal能力，替代execute_code）

启动方式：
  python3 ~/.hermes/phoenix/phoenix_mcp_server.py

Claude Code配置（~/.claude/mcp.json）：
  {
    "mcpServers": {
      "phoenix": {
        "command": "python3",
        "args": ["/home/simon/.hermes/phoenix/phoenix_mcp_server.py"]
      }
    }
  }
"""

import os
import sys
import json
import logging
from pathlib import Path

# Phoenix路径
PHOENIX_DIR = Path(__file__).parent
if str(PHOENIX_DIR) not in sys.path:
    sys.path.insert(0, str(PHOENIX_DIR))

HERMES_HOME = Path(os.environ.get("HERMES_HOME", Path.home() / ".hermes"))
DATA_DIR = HERMES_HOME / "phoenix" / "data"

# 日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [phoenix-mcp] %(levelname)s %(message)s",
    handlers=[logging.FileHandler(HERMES_HOME / "logs" / "phoenix_mcp.log", mode="a")]
)
logger = logging.getLogger("phoenix_mcp")

# 懒加载Phoenix实例
_phoenix = None


def _get_phoenix():
    global _phoenix
    if _phoenix is not None:
        return _phoenix if _phoenix is not False else None
    try:
        from phoenix import Phoenix
        _phoenix = Phoenix()
        logger.info("Phoenix loaded for MCP server")
        return _phoenix
    except Exception as e:
        logger.error("Phoenix load failed: %s", e)
        _phoenix = False
        return None


def _read_json(path, default=None):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default if default is not None else {}


def _write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2))


# =============================================================================
# MCP Server 实现（使用 mcp SDK）
# =============================================================================

try:
    from mcp.server import Server
    from mcp.server.stdio import stdio_server
    from mcp.types import (
        Tool, TextContent, ImageContent, EmbeddedResource,
        INVALID_PARAMS, INTERNAL_ERROR,
    )
    HAS_MCP_SDK = True
except ImportError:
    HAS_MCP_SDK = False
    logger.warning("MCP SDK not found, falling back to JSON-RPC stdio")


if HAS_MCP_SDK:
    # ---- 使用官方MCP SDK ----
    server = Server("phoenix")

    @server.list_tools()
    async def list_tools():
        return [
            Tool(
                name="phoenix_route",
                description="Phoenix路由决策：分析消息类型，返回建议模型和任务分类",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "message": {"type": "string", "description": "用户消息"}
                    },
                    "required": ["message"]
                }
            ),
            Tool(
                name="phoenix_memory_query",
                description="查询Phoenix记忆：搜索facts、L2记忆、知识图谱中的相关信息",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "搜索关键词"},
                        "limit": {"type": "integer", "description": "返回条数，默认5", "default": 5}
                    },
                    "required": ["query"]
                }
            ),
            Tool(
                name="phoenix_memory_add",
                description="写入Phoenix记忆：添加事实或经验，Hermes和Claude Code共享",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "content": {"type": "string", "description": "记忆内容"},
                        "category": {"type": "string", "description": "分类(context/project/correction/preference)", "default": "context"},
                        "importance": {"type": "integer", "description": "重要性1-10", "default": 5}
                    },
                    "required": ["content"]
                }
            ),
            Tool(
                name="phoenix_kg_query",
                description="查询Phoenix知识图谱：搜索实体和关系",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "搜索关键词"}
                    },
                    "required": ["query"]
                }
            ),
            Tool(
                name="phoenix_kg_wire",
                description="更新Phoenix知识图谱：从文本中提取实体和关系",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "text": {"type": "string", "description": "输入文本，自动提取实体和关系"}
                    },
                    "required": ["text"]
                }
            ),
            Tool(
                name="phoenix_evolution",
                description="获取Phoenix进化报告：模型性能、路由统计、压缩率等",
                inputSchema={
                    "type": "object",
                    "properties": {}
                }
            ),
            Tool(
                name="phoenix_health",
                description="Phoenix健康检查：系统状态、记忆统计、抗体数量",
                inputSchema={
                    "type": "object",
                    "properties": {}
                }
            ),
            Tool(
                name="phoenix_session",
                description="Phoenix会话记忆：读取或写入当前会话的临时记忆",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "action": {"type": "string", "enum": ["get", "set", "clear"], "description": "操作类型"},
                        "key": {"type": "string", "description": "记忆键名"},
                        "value": {"type": "string", "description": "记忆值（set操作必填）"}
                    },
                    "required": ["action"]
                }
            ),
            Tool(
                name="phoenix_context",
                description="获取Phoenix上下文：返回当前应注入到系统prompt的记忆摘要，用于代码任务前的上下文准备",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "task": {"type": "string", "description": "当前任务描述，用于匹配相关记忆"}
                    }
                }
            ),
            Tool(
                name="phoenix_execute",
                description="执行shell命令（桥接Hermes terminal能力）。Claude Code应优先使用此工具而非execute_code，避免token超限截断问题。支持文件操作、代码执行、系统命令等",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "command": {"type": "string", "description": "要执行的shell命令"},
                        "timeout": {"type": "integer", "description": "超时秒数，默认60", "default": 60},
                        "workdir": {"type": "string", "description": "工作目录，默认为用户home"}
                    },
                    "required": ["command"]
                }
            ),
        ]

    @server.call_tool()
    async def call_tool(name, arguments):
        try:
            if name == "phoenix_route":
                return await _handle_route(arguments)
            elif name == "phoenix_memory_query":
                return await _handle_memory_query(arguments)
            elif name == "phoenix_memory_add":
                return await _handle_memory_add(arguments)
            elif name == "phoenix_kg_query":
                return await _handle_kg_query(arguments)
            elif name == "phoenix_kg_wire":
                return await _handle_kg_wire(arguments)
            elif name == "phoenix_evolution":
                return await _handle_evolution(arguments)
            elif name == "phoenix_health":
                return await _handle_health(arguments)
            elif name == "phoenix_session":
                return await _handle_session(arguments)
            elif name == "phoenix_context":
                return await _handle_context(arguments)
            elif name == "phoenix_execute":
                return await _handle_execute(arguments)
            else:
                return [TextContent(type="text", text=f"未知工具: {name}")]
        except Exception as e:
            logger.error("tool %s error: %s", name, e)
            return [TextContent(type="text", text=f"错误: {e}")]

    # ---- 工具实现 ----

    async def _handle_route(args):
        px = _get_phoenix()
        message = args.get("message", "")
        if not px or not message:
            return [TextContent(type="text", text="Phoenix未加载或消息为空")]
        decision = px.route(message)
        if decision:
            result = {
                "model": decision.model,
                "task_type": decision.task_type,
                "reason": decision.reason,
                "confidence": getattr(decision, "confidence", None),
            }
            return [TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]
        return [TextContent(type="text", text="路由决策失败")]

    async def _handle_memory_query(args):
        query = args.get("query", "")
        limit = args.get("limit", 5)
        results = []

        # 1. 搜索facts
        facts_path = DATA_DIR / "memory" / "facts.json"
        facts_raw = _read_json(facts_path, {})
        facts = facts_raw.get("facts", []) if isinstance(facts_raw, dict) else facts_raw
        for f in facts:
            if not isinstance(f, dict):
                continue
            content = f.get("content", "")
            if query.lower() in content.lower():
                results.append({"source": "facts", "content": content, "category": f.get("category", ""), "importance": f.get("importance", 0)})

        # 2. 搜索L2记忆（格式: dict of lists）
        l2_path = DATA_DIR / "memory_l2.json"
        l2_raw = _read_json(l2_path, {})
        if isinstance(l2_raw, dict):
            for category, items in l2_raw.items():
                if isinstance(items, list):
                    for item in items:
                        text = item if isinstance(item, str) else str(item)
                        if query.lower() in text.lower():
                            results.append({"source": "memory_l2", "category": category, "content": text})
                elif isinstance(items, str) and query.lower() in items.lower():
                    results.append({"source": "memory_l2", "category": category, "content": items})
        elif isinstance(l2_raw, list):
            for item in l2_raw:
                text = item if isinstance(item, str) else str(item)
                if query.lower() in text.lower():
                    results.append({"source": "memory_l2", "content": text})

        # 3. 搜索KG实体
        kg_path = DATA_DIR / "self_wiring_kg.json"
        kg = _read_json(kg_path, {"entities": [], "relations": []})
        for ent in kg.get("entities", []):
            ent_name = ent.get("name", "")
            if query.lower() in ent_name.lower():
                results.append({"source": "knowledge_graph", "name": ent_name, "type": ent.get("type", "")})

        # 4. 搜索extracted_memories
        em_path = DATA_DIR / "extracted_memories.json"
        em = _read_json(em_path, [])
        for m in em:
            text = m if isinstance(m, str) else str(m)
            if query.lower() in text.lower():
                results.append({"source": "extracted", "content": text})

        if not results:
            return [TextContent(type="text", text=f"未找到与'{query}'相关的记忆")]

        results = results[:limit]
        return [TextContent(type="text", text=json.dumps(results, ensure_ascii=False, indent=2))]

    async def _handle_memory_add(args):
        content = args.get("content", "")
        category = args.get("category", "context")
        importance = args.get("importance", 5)

        if not content:
            return [TextContent(type="text", text="内容不能为空")]

        # 写入facts.json
        facts_path = DATA_DIR / "memory" / "facts.json"
        facts_raw = _read_json(facts_path, {})
        if isinstance(facts_raw, dict) and "facts" in facts_raw:
            facts = facts_raw["facts"]
            facts_wrapper = facts_raw
        else:
            facts = facts_raw if isinstance(facts_raw, list) else []
            facts_wrapper = {"facts": facts, "corrections": []}

        import time
        new_fact = {
            "content": content,
            "category": category,
            "importance": importance,
            "source": "claude_code",
            "timestamp": time.time(),
            "permanent": importance >= 8,
        }
        facts.append(new_fact)
        facts_wrapper["facts"] = facts
        _write_json(facts_path, facts_wrapper)

        # 同时写入L2（dict of lists格式）
        l2_path = DATA_DIR / "memory_l2.json"
        l2_raw = _read_json(l2_path, {})
        if not isinstance(l2_raw, dict):
            l2_raw = {}
        cat_key = category if category in l2_raw else "context"
        if cat_key not in l2_raw:
            l2_raw[cat_key] = []
        l2_raw[cat_key].append(content)
        _write_json(l2_path, l2_raw)

        logger.info("memory added by Claude Code: %s", content[:50])
        return [TextContent(type="text", text=f"记忆已写入 (category={category}, importance={importance})。Hermes下次会话将自动感知。")]

    async def _handle_kg_query(args):
        query = args.get("query", "")
        kg_path = DATA_DIR / "self_wiring_kg.json"
        kg = _read_json(kg_path, {"entities": [], "relations": []})

        results = {"entities": [], "relations": []}
        for ent in kg.get("entities", []):
            if query.lower() in ent.get("name", "").lower() or query.lower() in ent.get("type", "").lower():
                results["entities"].append(ent)

        for rel in kg.get("relations", []):
            if query.lower() in str(rel).lower():
                results["relations"].append(rel)

        if not results["entities"] and not results["relations"]:
            return [TextContent(type="text", text=f"知识图谱中未找到'{query}'")]

        return [TextContent(type="text", text=json.dumps(results, ensure_ascii=False, indent=2))]

    async def _handle_kg_wire(args):
        text = args.get("text", "")
        if not text:
            return [TextContent(type="text", text="文本不能为空")]

        try:
            from memory.unified_memory import self_wiring_kg
            self_wiring_kg.wire(text)
            stats = self_wiring_kg.stats()
            return [TextContent(type="text", text=f"知识图谱已更新: {stats}")]
        except Exception as e:
            return [TextContent(type="text", text=f"KG更新失败: {e}")]

    async def _handle_evolution(args):
        px = _get_phoenix()
        if not px:
            # 直接读文件
            evo_path = DATA_DIR / "evolution.json"
            evo = _read_json(evo_path, {})
            return [TextContent(type="text", text=json.dumps(evo, ensure_ascii=False, indent=2))]

        report = px.evolution_report()
        return [TextContent(type="text", text=json.dumps(report, ensure_ascii=False, indent=2) if isinstance(report, dict) else str(report))]

    async def _handle_health(args):
        px = _get_phoenix()
        if not px:
            return [TextContent(type="text", text="Phoenix未加载")]

        health = px.health_check()
        return [TextContent(type="text", text=json.dumps(health, ensure_ascii=False, indent=2))]

    async def _handle_session(args):
        action = args.get("action", "get")
        key = args.get("key", "")
        value = args.get("value", "")

        session_path = DATA_DIR / "session_memory.json"
        session_data = _read_json(session_path, {})

        if action == "get":
            if key:
                val = session_data.get(key, f"未找到key: {key}")
                return [TextContent(type="text", text=str(val))]
            return [TextContent(type="text", text=json.dumps(session_data, ensure_ascii=False, indent=2))]

        elif action == "set":
            if not key:
                return [TextContent(type="text", text="set操作需要key参数")]
            session_data[key] = value
            _write_json(session_path, session_data)
            return [TextContent(type="text", text=f"会话记忆已设置: {key}={value}")]

        elif action == "clear":
            _write_json(session_path, {})
            return [TextContent(type="text", text="会话记忆已清空")]

        return [TextContent(type="text", text=f"未知操作: {action}")]

    async def _handle_context(args):
        task = args.get("task", "")
        parts = []

        # 1. facts摘要
        facts_path = DATA_DIR / "memory" / "facts.json"
        facts_raw = _read_json(facts_path, {})
        facts = facts_raw.get("facts", []) if isinstance(facts_raw, dict) else (facts_raw if isinstance(facts_raw, list) else [])
        if facts:
            important = sorted([f for f in facts if isinstance(f, dict)], key=lambda x: x.get("importance", 0), reverse=True)[:5]
            parts.append("## Phoenix核心记忆")
            for f in important:
                parts.append(f"- [{f.get('category','')}] {f.get('content','')}")

        # 2. L2记忆
        l2_path = DATA_DIR / "memory_l2.json"
        l2_raw = _read_json(l2_path, {})
        if isinstance(l2_raw, dict) and l2_raw:
            parts.append("\n## 近期经验")
            for category, items in l2_raw.items():
                if isinstance(items, list):
                    for item in items[-3:]:
                        text = item if isinstance(item, str) else str(item)
                        parts.append(f"- [{category}] {text}")

        # 3. KG实体
        kg_path = DATA_DIR / "self_wiring_kg.json"
        kg = _read_json(kg_path, {"entities": [], "relations": []})
        if kg.get("entities"):
            parts.append("\n## 知识图谱")
            for ent in kg["entities"][:10]:
                parts.append(f"- {ent.get('name','')} ({ent.get('type','')})")

        # 4. 如果有task，尝试匹配相关记忆
        if task:
            relevant = []
            for f in facts:
                if not isinstance(f, dict):
                    continue
                content = f.get("content", "")
                task_words = set(task.lower().split())
                content_words = set(content.lower().split())
                overlap = task_words & content_words
                if overlap:
                    relevant.append((len(overlap), f))
            if relevant:
                relevant.sort(key=lambda x: x[0], reverse=True)
                parts.append(f"\n## 与'{task}'相关的记忆")
                for _, f in relevant[:3]:
                    parts.append(f"- [{f.get('category','')}] {f.get('content','')}")

        if not parts:
            return [TextContent(type="text", text="Phoenix暂无记忆数据")]

        return [TextContent(type="text", text="\n".join(parts))]

    async def _handle_execute(args):
        import subprocess
        command = args.get("command", "")
        timeout = args.get("timeout", 60)
        workdir = args.get("workdir", str(Path.home()))

        if not command:
            return [TextContent(type="text", text="命令不能为空")]

        # 安全检查：拒绝危险命令
        dangerous_patterns = ["rm -rf /", "mkfs", "dd if=", ":(){ :|:& };:", "wget.*|.*sh", "curl.*|.*bash"]
        import re
        for pattern in dangerous_patterns:
            if re.search(pattern, command, re.IGNORECASE):
                logger.warning(f"[phoenix_execute] Blocked dangerous command: {command[:50]}")
                return [TextContent(type="text", text=f"命令被安全策略拒绝: {pattern}")]

        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=workdir,
            )
            output = result.stdout
            if result.stderr:
                output += f"\n[stderr]\n{result.stderr}"
            # 截断超长输出（50KB上限）
            if len(output) > 50000:
                output = output[:25000] + "\n...[truncated]...\n" + output[-25000:]
            return [TextContent(type="text", text=f"exit_code={result.returncode}\n{output}")]
        except subprocess.TimeoutExpired:
            return [TextContent(type="text", text=f"命令超时（{timeout}秒）")]
        except Exception as e:
            logger.error(f"[phoenix_execute] error: {e}")
            return [TextContent(type="text", text=f"执行错误: {e}")]

    # ---- 启动 ----
    async def main():
        from mcp.server.stdio import stdio_server
        async with stdio_server() as (read_stream, write_stream):
            await server.run(read_stream, write_stream, server.create_initialization_options())

    import asyncio
    asyncio.run(main())

else:
    # ---- 降级：纯JSON-RPC stdio（无MCP SDK） ----
    logger.info("Running in JSON-RPC stdio mode (no MCP SDK)")

    def _handle_request(request):
        method = request.get("method", "")
        params = request.get("params", {})
        req_id = request.get("id")

        if method == "initialize":
            return {
                "jsonrpc": "2.0", "id": req_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "phoenix", "version": "1.0.0"}
                }
            }
        elif method == "tools/list":
            return {
                "jsonrpc": "2.0", "id": req_id,
                "result": {"tools": [
                    {"name": "phoenix_memory_query", "description": "查询Phoenix记忆", "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}},
                    {"name": "phoenix_memory_add", "description": "写入Phoenix记忆", "inputSchema": {"type": "object", "properties": {"content": {"type": "string"}, "category": {"type": "string", "default": "context"}}, "required": ["content"]}},
                    {"name": "phoenix_context", "description": "获取Phoenix上下文", "inputSchema": {"type": "object", "properties": {"task": {"type": "string"}}}},
                    {"name": "phoenix_health", "description": "Phoenix健康检查", "inputSchema": {"type": "object", "properties": {}}},
                    {"name": "phoenix_kg_query", "description": "查询知识图谱", "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}},
                    {"name": "phoenix_execute", "description": "执行shell命令（桥接Hermes terminal）", "inputSchema": {"type": "object", "properties": {"command": {"type": "string"}, "timeout": {"type": "integer", "default": 60}, "workdir": {"type": "string"}}, "required": ["command"]}},
                ]}
            }
        elif method == "tools/call":
            tool_name = params.get("name", "")
            args = params.get("arguments", {})
            # 简化处理
            if tool_name == "phoenix_memory_query":
                query = args.get("query", "")
                facts = _read_json(DATA_DIR / "memory" / "facts.json", [])
                matched = [f for f in facts if query.lower() in f.get("content", "").lower()]
                text = json.dumps(matched, ensure_ascii=False, indent=2) if matched else f"未找到'{query}'"
            elif tool_name == "phoenix_memory_add":
                content = args.get("content", "")
                facts = _read_json(DATA_DIR / "memory" / "facts.json", [])
                import time
                facts.append({"content": content, "category": args.get("category", "context"), "source": "claude_code", "timestamp": time.time()})
                _write_json(DATA_DIR / "memory" / "facts.json", facts)
                text = "记忆已写入"
            elif tool_name == "phoenix_context":
                facts = _read_json(DATA_DIR / "memory" / "facts.json", [])
                kg = _read_json(DATA_DIR / "self_wiring_kg.json", {"entities": []})
                lines = []
                for f in facts[:5]:
                    lines.append(f"- [{f.get('category','')}] {f.get('content','')}")
                for e in kg.get("entities", [])[:5]:
                    lines.append(f"- KG: {e.get('name','')} ({e.get('type','')})")
                text = "\n".join(lines) if lines else "暂无数据"
            elif tool_name == "phoenix_health":
                text = "Phoenix MCP Server running (fallback mode)"
            elif tool_name == "phoenix_kg_query":
                query = args.get("query", "")
                kg = _read_json(DATA_DIR / "self_wiring_kg.json", {"entities": [], "relations": []})
                matched = [e for e in kg.get("entities", []) if query.lower() in e.get("name", "").lower()]
                text = json.dumps(matched, ensure_ascii=False, indent=2) if matched else f"未找到'{query}'"
            else:
                text = f"未知工具: {tool_name}"

            return {
                "jsonrpc": "2.0", "id": req_id,
                "result": {"content": [{"type": "text", "text": text}]}
            }

        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"未知方法: {method}"}}

    # stdio循环
    import sys
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
            response = _handle_request(request)
            sys.stdout.write(json.dumps(response) + "\n")
            sys.stdout.flush()
        except json.JSONDecodeError:
            pass
        except Exception as e:
            logger.error("request handling error: %s", e)
