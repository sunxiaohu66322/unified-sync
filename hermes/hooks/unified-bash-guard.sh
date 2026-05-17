#!/bin/bash
# unified-bash-guard.sh — Bash工具统一守卫
# v1.1: Windows MSYS2路径兼容

set -euo pipefail

# === MSYS2路径兼容（Windows Git Bash用/mnt/c/格式） ===
if [ -d "/mnt/c/Users/Administrator/.local/bin" ] && [ -f "/mnt/c/Users/Administrator/.local/bin/rtk.exe" ]; then
    export PATH="/mnt/c/Users/Administrator/.local/bin:$PATH"
fi
if [ -d "/c/Users/Administrator/.local/bin" ] && [ -f "/c/Users/Administrator/.local/bin/rtk.exe" ]; then
    export PATH="/c/Users/Administrator/.local/bin:$PATH"
fi

INPUT=$(cat)
TOOL_NAME=$(echo "$INPUT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('tool_name',''))" 2>/dev/null || echo "")
TOOL_INPUT=$(echo "$INPUT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('tool_input',{}).get('command','') if d.get('tool_name','')=='Bash' else '')" 2>/dev/null || echo "")

if [ "$TOOL_NAME" != "Bash" ] || [ -z "$TOOL_INPUT" ]; then
    python3 -c "import json; print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'allow', 'permissionDecisionReason': 'unified-guard: non-Bash tool'}}))"
    exit 0
fi

CMD="$TOOL_INPUT"

RTK_CMD=""
# MSYS2: command -v doesn't find .exe files without extension
# Try common locations first
for rtk_exe in /mnt/c/Users/Administrator/.local/bin/rtk.exe "$HOME/.local/bin/rtk.exe" "$(command -v rtk 2>/dev/null)"; do
    [ -x "$rtk_exe" ] && RTK_CMD="$rtk_exe" && break
done

RTK_RESULT=""
if [ -n "$RTK_CMD" ]; then
    RTK_RESULT=$(echo "$INPUT" | "$RTK_CMD" hook claude 2>/dev/null || echo "")
fi

if [ -n "$RTK_RESULT" ]; then
    RTK_DECISION=$(echo "$RTK_RESULT" | python3 -c "
import sys, json
try:
    d = json.load(sys.stdin)
    print(d.get('hookSpecificOutput', {}).get('permissionDecision', ''))
except:
    print('')
" 2>/dev/null || echo "")
    if [ "$RTK_DECISION" = "deny" ]; then
        echo "$RTK_RESULT"
        exit 0
    fi
fi

BLOCKED_PATTERNS=(
    "rm -rf /|禁止递归删除根目录"
    "rm -rf ~|禁止递归删除home目录"
    "rm -rf /home|禁止递归删除home目录"
    "curl.*\|.*>.*\.ssh|禁止写入SSH目录"
    "curl.*\|.*>.*\.aws|禁止写入AWS目录"
    "curl.*\|.*>.*\.gnupg|禁止写入GPG目录"
    "wget.*\|.*>.*\.ssh|禁止写入SSH目录"
    "chmod 777 /|禁止修改根目录权限"
    "chown.* / |禁止修改根目录所有权"
    "mkfs\.|禁止格式化磁盘"
    "dd if=.*of=/dev|禁止直接写磁盘设备"
    ":(){ :|:& };:|禁止fork炸弹"
    "> /etc/passwd|禁止覆写密码文件"
    "> /etc/shadow|禁止覆写影子密码文件"
    "> /etc/sudoers|禁止覆写sudo配置"
    "systemctl disable|禁止禁用系统服务"
    "iptables -F|禁止清空防火墙规则"
    "crontab -r|禁止删除所有cron任务"
)

for pattern_desc in "${BLOCKED_PATTERNS[@]}"; do
    PATTERN="${pattern_desc%%|*}"
    DESC="${pattern_desc##*|}"
    if echo "$CMD" | grep -qE "$PATTERN" 2>/dev/null; then
        python3 -c "import json,sys; print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny', 'permissionDecisionReason': f'鲁班安全守卫: {sys.argv[1]}'}}))" "$DESC"
        exit 0
    fi
done

SENSITIVE_WRITE_PATHS=(
    "/.ssh/" "/.aws/" "/.gnupg/"
    "/etc/passwd" "/etc/shadow" "/etc/sudoers" "/etc/ssh/"
)

for sp in "${SENSITIVE_WRITE_PATHS[@]}"; do
    if echo "$CMD" | grep -qE "(>|>>).*${sp}" 2>/dev/null; then
        python3 -c "import json,sys; print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny', 'permissionDecisionReason': f'鲁班安全守卫: 禁止写入敏感路径 {sys.argv[1]}'}}))" "$sp"
        exit 0
    fi
    if echo "$CMD" | grep -qE "(cp|mv|install).*${sp}" 2>/dev/null; then
        python3 -c "import json,sys; print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny', 'permissionDecisionReason': f'鲁班安全守卫: 禁止复制/移动到敏感路径 {sys.argv[1]}'}}))" "$sp"
        exit 0
    fi
done

if [ -n "$RTK_RESULT" ]; then
    RTK_UPDATED=$(echo "$RTK_RESULT" | python3 -c "
import sys, json
try:
    d = json.load(sys.stdin)
    updated = d.get('hookSpecificOutput', {}).get('updatedInput', None)
    if updated:
        print(json.dumps(updated))
    else:
        print('')
except:
    print('')
" 2>/dev/null || echo "")
    if [ -n "$RTK_UPDATED" ]; then
        python3 -c "
import json, sys
updated = json.loads(sys.argv[1])
print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'allow', 'permissionDecisionReason': 'unified-guard: allowed (with rtk updatedInput)', 'updatedInput': updated}}))
" "$RTK_UPDATED"
        exit 0
    fi
fi

python3 -c "import json; print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'allow', 'permissionDecisionReason': 'unified-guard: command allowed'}}))"
exit 0
