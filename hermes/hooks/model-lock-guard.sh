#!/usr/bin/env bash
# Hermes 模型锁定守卫
# 拦截对模型配置文件的未授权修改
# 只有用户在 Claude Code 中明确指示"改模型"时才允许修改
#
# 2026-05-10 v1.2 - 修复JSON输出格式适配Claude Code 2.1.x
#   - 使用 permissionDecision/permissionDecisionReason 字段（非 shouldProceed）
#   - 参考 noonafter 逆向分析：错误字段名被静默忽略

# 从 stdin 读取 tool input JSON
INPUT=$(cat)

# 提取 file_path
FILE_PATH=$(echo "$INPUT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('tool_input',{}).get('file_path','') or d.get('file_path',''))" 2>/dev/null)

if [ -z "$FILE_PATH" ]; then
    # 无file_path，允许通过
    python3 -c "import json; print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'allow', 'permissionDecisionReason': 'model-lock: no file_path'}}))"
    exit 0
fi

# 受保护的文件列表
PROTECTED_FILES=(
    "$HOME/.hermes/config.yaml"
    "$HOME/.hermes/models.conf"
    "$HOME/.hermes/secrets.env"
    "$HOME/.hermes/.env"
    "$HOME/.claude/settings.json"
    "$HOME/.claude/settings.local.json"
)

# 检查是否匹配受保护文件
for f in "${PROTECTED_FILES[@]}"; do
    if [ "$FILE_PATH" = "$f" ]; then
        # 检查是否有解锁令牌
        UNLOCK_FILE="$HOME/.hermes/.model_unlock"
        if [ -f "$UNLOCK_FILE" ]; then
            # 解锁令牌存在，允许修改（但自动删除令牌）
            rm -f "$UNLOCK_FILE"
            python3 -c "import json; print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'allow', 'permissionDecisionReason': 'model-lock: unlock token consumed'}}))"
            exit 0
        fi
        # 拒绝修改 — 使用正确的JSON格式
        python3 -c "import json,sys; print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny', 'permissionDecisionReason': f'模型配置文件 {sys.argv[1]} 受锁定保护。如需修改模型，请明确指示 改模型。'}}))" "$(basename $FILE_PATH)"
        exit 0
    fi
done

# 不匹配受保护文件，允许通过
python3 -c "import json; print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'allow', 'permissionDecisionReason': 'model-lock: file not protected'}}))"
exit 0
