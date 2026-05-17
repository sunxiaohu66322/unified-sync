# Phoenix MCP Server 降级模式诊断与修复

## 问题现象

Claude Code 的 Phoenix MCP 工具只有 6 个可用（降级模式），缺少：
- `phoenix_route`
- `phoenix_kg_wire`
- `phoenix_session`
- `phoenix_evolution`

完整模式应有 9 个工具。

## 根因

`~/.claude/mcp.json` 中 phoenix 条目配置了 `python3`（系统默认），但：
- 系统 python3 没有 `mcp` SDK（只有 `mcp_serve` 辅助包）
- hermes-agent venv 的 python3 才包含 `mcp 1.27.0`

## 诊断命令

```bash
# 1. 检查系统python3是否有mcp SDK
python3 -c "from mcp.server import Server; print('OK')"
# 期望: ModuleNotFoundError

# 2. 检查hermes-agent venv python3
/home/simon/.hermes/hermes-agent/venv/bin/python3 -c "from mcp.server import Server; print('OK')"
# 期望: OK

# 3. 验证MCP server类型（看protocolVersion和capabilities）
echo '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"1.0"}}}' | python3 /path/to/phoenix_mcp_server.py
# 降级模式: serverInfo.version = "1.0.0"
# 完整模式: serverInfo.version = "1.27.0" (MCP SDK版本)
```

## 修复

编辑 `~/.claude/mcp.json`，将 phoenix 条目改为：

```json
"phoenix": {
  "command": "/home/simon/.hermes/hermes-agent/venv/bin/python3",
  "args": ["/home/simon/.hermes/phoenix/phoenix_mcp_server.py"],
  "env": {}
}
```

注意：`start_phoenix_mcp.sh` 已经正确用了 hermes-agent venv，但 Claude Code 不走那个脚本，直接用 mcp.json 中的 command。

## 验证

修复后，Claude Code 下次启动时发送 `initialize` 会得到：
- `serverInfo.version: "1.27.0"` (不是 "1.0.0")
- `capabilities.tools.listChanged: false` (不是缺失)
- `capabilities` 包含 `experimental` 字段

## 降级模式 vs 完整模式对比

| 特性 | 降级模式 (HAS_MCP_SDK=False) | 完整模式 |
|------|------|---------|
| `from mcp.server import Server` | ImportError | 正常 |
| tools/list 工具数 | 6个 | 9个 |
| serverInfo.version | "1.0.0" | "1.27.0" |
| `phoenix_route` | ❌ 缺失 | ✅ 有 |
| `phoenix_kg_wire` | ❌ 缺失 | ✅ 有 |
| `phoenix_session` | ❌ 缺失 | ✅ 有 |
| `phoenix_evolution` | ❌ 缺失 | ✅ 有 |

## 相关文件

- `~/.claude/mcp.json` — MCP server 配置（需修复）
- `~/.claude/mcp.json.bak` — 备份
- `/home/simon/.hermes/phoenix/phoenix_mcp_server.py` — Phoenix MCP Server
- `/home/simon/.hermes/hermes-agent/venv/bin/python3` — 有 mcp SDK 的 Python
