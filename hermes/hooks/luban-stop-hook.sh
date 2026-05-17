#!/bin/bash
# luban-stop-hook.sh — Claude Code Stop/SessionEnd hook
# 当鲁班(Claude Code)完成任务时，写入latest.json并通知Hermes
# 
# 触发方式：Claude Code Stop/SessionEnd hook
# 输入：JSON via stdin (session_id, transcript_path, cwd, etc.)
#
# Feature flag: LUBAN_STOP_HOOK=0 可禁用

set -euo pipefail

# Feature flag check
if [ "${LUBAN_STOP_HOOK:-1}" = "0" ]; then
    exit 0
fi

RESULT_DIR="C:/Users/Administrator/.hermes/luban/results"
LATEST_FILE="$RESULT_DIR/latest.json"
LOG_FILE="C:/Users/Administrator/.hermes/logs/luban-stop-hook.log"

# Ensure directories exist
mkdir -p "$RESULT_DIR"

# Read hook input from stdin
INPUT=$(cat || echo "{}")

# Extract session_id
SESSION_ID=$(echo "$INPUT" | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    print(data.get('session_id', 'unknown'))
except:
    print('unknown')
" 2>/dev/null || echo "unknown")

# Extract transcript_path if available
TRANSCRIPT_PATH=$(echo "$INPUT" | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    print(data.get('transcript_path', ''))
except:
    print('')
" 2>/dev/null || echo "")

# Extract hook event name
EVENT_NAME=$(echo "$INPUT" | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    print(data.get('hook_event_name', 'Stop'))
except:
    print('Stop')
" 2>/dev/null || echo "Stop")

# Write latest.json (data channel — persistent, survives restarts)
python3 -c "
import json, datetime
data = {
    'session_id': '$SESSION_ID',
    'event': '$EVENT_NAME',
    'completed_at': datetime.datetime.now().isoformat(),
    'status': 'completed',
    'transcript_path': '$TRANSCRIPT_PATH',
    'cwd': '$(pwd)'
}
with open('$LATEST_FILE', 'w') as f:
    json.dump(data, f, indent=2)
# Also write session-specific file for concurrent safety
with open('$RESULT_DIR/${SESSION_ID}.json', 'w') as f:
    json.dump(data, f, indent=2)
" 2>/dev/null || true

# Signal channel — notify Hermes via Hermes MCP tool (if Hermes is connected)
# We use file-based signaling instead of HTTP API to avoid gateway dependency
HERMES_GATEWAY_PORT=${HERMES_GATEWAY_PORT:-18432}
# Try Hermes MCP tool notification (fire and forget, non-blocking)
# Hermes MCP server checks latest.json on each call, so this is the signal
curl -s -X POST "http://127.0.0.1:${HERMES_GATEWAY_PORT}/v1/chat/completions" \
    -H "Content-Type: application/json" \
    -d "{\"model\":\"dummy\",\"messages\":[{\"role\":\"user\",\"content\":\"__LUBAN_COMPLETE__\"}],\"max_tokens\":1}" \
    --max-time 3 2>/dev/null || true

# Log
echo "[$(date -Iseconds)] Stop hook fired: session=${SESSION_ID} event=${EVENT_NAME}" >> "$LOG_FILE" 2>/dev/null || true

exit 0