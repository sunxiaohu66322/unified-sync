#!/usr/bin/env bash
# 鲁班MCP Server健康检查脚本
# 用法: bash verify-luban-mcp.sh
# 检查: 1) mcp_server.py存在 2) allowed_workdirs.json存在 3) config.yaml注册 4) gateway子进程运行 5) MCP工具可用

set -euo pipefail

VENV_PY="/home/simon/.hermes/hermes-agent/venv/bin/python3"
MCP_SERVER="/home/simon/.hermes/luban/mcp_server.py"
ALLOWED_WD="/home/simon/.hermes/luban/allowed_workdirs.json"
CONFIG="/home/simon/.hermes/config.yaml"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

pass() { echo -e "${GREEN}✅ $1${NC}"; }
fail() { echo -e "${RED}❌ $1${NC}"; }
warn() { echo -e "${YELLOW}⚠️  $1${NC}"; }

echo "=== 鲁班MCP Server健康检查 ==="

# 1. 文件存在性
[ -f "$MCP_SERVER" ] && pass "mcp_server.py存在 ($(wc -l < "$MCP_SERVER")行)" || fail "mcp_server.py不存在"
[ -f "$ALLOWED_WD" ] && pass "allowed_workdirs.json存在" || fail "allowed_workdirs.json不存在"

# 2. config.yaml注册
if grep -q "^  luban:" "$CONFIG" 2>/dev/null; then
    pass "config.yaml中已注册luban MCP server"
else
    fail "config.yaml中未注册luban MCP server"
fi

# 3. Gateway子进程
GW_PID=$(pgrep -f "hermes gateway run" | head -1 2>/dev/null || true)
if [ -n "$GW_PID" ]; then
    LUBAN_PID=$(ps --ppid "$GW_PID" -o pid,cmd 2>/dev/null | grep "mcp_server.py" | awk '{print $1}' || true)
    if [ -n "$LUBAN_PID" ]; then
        pass "luban MCP Server子进程运行中 (PID $LUBAN_PID)"
    else
        warn "gateway运行中但luban子进程未找到——可能需要重启gateway"
    fi
else
    fail "gateway未运行"
fi

# 4. MCP工具可用性（通过hermes CLI）
if command -v hermes &>/dev/null; then
    if hermes tools list 2>/dev/null | grep -q "luban"; then
        pass "hermes tools list显示luban工具"
    else
        warn "hermes tools list未显示luban——可能需要新会话"
    fi
fi

# 5. MCP Server JSON-RPC测试
echo ""
echo "--- MCP Server JSON-RPC测试 ---"
RESULT=$(echo '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"verify","version":"1.0"}}}' \
    | timeout 10 "$VENV_PY" "$MCP_SERVER" 2>/dev/null || true)

if echo "$RESULT" | grep -q '"serverInfo"'; then
    SERVER_NAME=$(echo "$RESULT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['result']['serverInfo']['name'])" 2>/dev/null || echo "?")
    SERVER_VER=$(echo "$RESULT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['result']['serverInfo']['version'])" 2>/dev/null || echo "?")
    pass "MCP Server响应正常 (name=$SERVER_NAME, version=$SERVER_VER)"
else
    fail "MCP Server无响应或启动失败"
fi

# 6. luban_health_check
HEALTH_RESULT=$(
    (echo '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"verify","version":"1.0"}}}'
    sleep 1
    echo '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"luban_health_check","arguments":{}}}'
    sleep 5
    ) | timeout 20 "$VENV_PY" "$MCP_SERVER" 2>/dev/null || true
)

if echo "$HEALTH_RESULT" | grep -q '"available": true'; then
    CC_VER=$(echo "$HEALTH_RESULT" | python3 -c "
import sys,json
for line in sys.stdin:
    try:
        d=json.loads(line.strip())
        if d.get('id')==3:
            content=d['result']['content'][0]['text']
            h=json.loads(content)
            print(h.get('claude_version','?'))
    except: pass
" 2>/dev/null || echo "?")
    pass "luban_health_check通过 (Claude Code: $CC_VER)"
else
    fail "luban_health_check失败——Claude Code CLI不可用或API不可达"
fi

echo ""
echo "=== 检查完成 ==="
