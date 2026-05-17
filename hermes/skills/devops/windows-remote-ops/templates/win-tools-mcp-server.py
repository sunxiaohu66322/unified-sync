#!/usr/bin/env python3
"""
win-tools MCP Server - Linux端通过SSH操控Windows 3号工作站
stdio MCP协议，适配Hermes config.yaml中的mcp_servers配置

提供3个工具:
  - win_exec: 在Windows上执行PowerShell命令
  - win_health: 检查MCP Bridge健康状态
  - win_playwright_call: 调用Windows端Playwright浏览器工具

配置方法 (Linux端 ~/.hermes/config.yaml):
  mcp_servers:
    win-tools:
      command: python3
      args:
      - /home/simon/.hermes/mcp-servers/win-tools/server.py
      timeout: 90
      connect_timeout: 30
"""
import json
import sys
import subprocess
import urllib.request
import urllib.error

# Windows 3号连接信息
WIN_HOST = "192.168.0.107"
WIN_USER = "Administrator"
BRIDGE_PORT = 9120  # Windows端MCP Bridge端口

def ssh_exec(cmd: str, timeout: int = 30) -> str:
    """通过SSH在Windows上执行命令"""
    result = subprocess.run(
        ["ssh", "-o", "ConnectTimeout=5", "-o", "StrictHostKeyChecking=no",
         f"{WIN_USER}@{WIN_HOST}", cmd],
        capture_output=True, text=True, timeout=timeout,
        encoding='utf-8', errors='replace'
    )
    return result.stdout.strip()

def bridge_call(server: str, tool: str, arguments: dict, timeout: int = 60) -> dict:
    """通过SSH+curl调用Windows端MCP Bridge"""
    # 构造curl命令，通过SSH执行
    payload = json.dumps({
        "server": server, "tool": tool,
        "arguments": arguments, "timeout": timeout
    })
    # 用临时文件避免引号转义问题
    import tempfile, os
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        f.write(payload)
        tmpfile = f.name
    try:
        # SCP传文件到Windows
        win_tmp = "C:/Users/Administrator/_mcp_req.json"
        subprocess.run(["scp", "-o", "StrictHostKeyChecking=no", tmpfile,
                        f"{WIN_USER}@{WIN_HOST}:{win_tmp}"],
                       capture_output=True, timeout=10)
        # SSH执行curl
        result = ssh_exec(
            f"curl -s -m {timeout+10} -X POST http://127.0.0.1:{BRIDGE_PORT}/mcp/call "
            f"-H \"Content-Type: application/json\" -d @{win_tmp}",
            timeout=timeout + 20
        )
        return json.loads(result) if result else {"error": "Empty response"}
    except Exception as e:
        return {"error": f"Bridge call failed: {e}"}
    finally:
        os.unlink(tmpfile)

def handle_request(request: dict) -> dict:
    """处理MCP JSON-RPC请求"""
    method = request.get("method", "")
    req_id = request.get("id")
    params = request.get("params", {})

    if method == "initialize":
        return {
            "jsonrpc": "2.0", "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "win-tools", "version": "1.0.0"}
            }
        }

    elif method == "tools/list":
        return {
            "jsonrpc": "2.0", "id": req_id,
            "result": {
                "tools": [
                    {
                        "name": "win_exec",
                        "description": "在Windows 3号工作站上执行PowerShell命令",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "command": {"type": "string", "description": "PowerShell命令"}
                            },
                            "required": ["command"]
                        }
                    },
                    {
                        "name": "win_health",
                        "description": "检查Windows 3号工作站MCP Bridge健康状态",
                        "inputSchema": {"type": "object", "properties": {}}
                    },
                    {
                        "name": "win_playwright_call",
                        "description": "在Windows 3号上调用Playwright浏览器工具",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "tool": {"type": "string", "description": "Playwright工具名"},
                                "arguments": {"type": "object", "description": "工具参数", "default": {}}
                            },
                            "required": ["tool"]
                        }
                    }
                ]
            }
        }

    elif method == "tools/call":
        tool_name = params.get("name", "")
        arguments = params.get("arguments", {})

        if tool_name == "win_exec":
            cmd = arguments.get("command", "")
            result = ssh_exec(f'powershell -Command "{cmd}"', timeout=60)
            return {"jsonrpc": "2.0", "id": req_id,
                    "result": {"content": [{"type": "text", "text": result}]}}

        elif tool_name == "win_health":
            result = ssh_exec(f"curl -s http://127.0.0.1:{BRIDGE_PORT}/health", timeout=10)
            return {"jsonrpc": "2.0", "id": req_id,
                    "result": {"content": [{"type": "text", "text": result}]}}

        elif tool_name == "win_playwright_call":
            pw_tool = arguments.get("tool", "")
            pw_args = arguments.get("arguments", {})
            result = bridge_call("playwright", pw_tool, pw_args, timeout=60)
            text = json.dumps(result, ensure_ascii=False, indent=2)
            return {"jsonrpc": "2.0", "id": req_id,
                    "result": {"content": [{"type": "text", "text": text}]}}

        else:
            return {"jsonrpc": "2.0", "id": req_id,
                    "error": {"code": -1, "message": f"Unknown tool: {tool_name}"}}

    elif method == "notifications/initialized":
        return None

    else:
        return {"jsonrpc": "2.0", "id": req_id,
                "error": {"code": -1, "message": f"Unknown method: {method}"}}

def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
            response = handle_request(request)
            if response is not None:
                print(json.dumps(response), flush=True)
        except json.JSONDecodeError:
            pass
        except Exception as e:
            print(json.dumps({"jsonrpc": "2.0", "id": None,
                              "error": {"code": -1, "message": str(e)}}), flush=True)

if __name__ == "__main__":
    main()
