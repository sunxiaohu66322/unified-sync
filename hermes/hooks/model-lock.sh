#!/usr/bin/env bash
# Hermes 模型锁定管理工具
# 用法:
#   model-lock.sh unlock  - 临时解锁（一次性，修改后自动重新锁定）
#   model-lock.sh lock    - 立即锁定
#   model-lock.sh status  - 查看锁定状态

UNLOCK_FILE="$HOME/.hermes/.model_unlock"
LOCK_FLAG="$HOME/.hermes/.model_lock_enabled"

case "${1:-status}" in
    unlock)
        touch "$UNLOCK_FILE"
        echo "模型配置已临时解锁 - 下次修改后自动重新锁定"
        ;;
    lock)
        rm -f "$UNLOCK_FILE"
        touch "$LOCK_FLAG"
        echo "模型配置已锁定"
        ;;
    status)
        if [ -f "$UNLOCK_FILE" ]; then
            echo "状态: 临时解锁中（一次性，修改后自动锁定）"
        else
            echo "状态: 已锁定"
        fi
        echo ""
        echo "受保护文件:"
        echo "  - ~/.hermes/config.yaml"
        echo "  - ~/.hermes/models.conf"
        echo "  - ~/.hermes/secrets.env"
        echo "  - ~/.hermes/.env"
        echo "  - ~/.claude/settings.json"
        echo "  - ~/.claude/settings.local.json"
        ;;
    *)
        echo "用法: model-lock.sh [unlock|lock|status]"
        exit 1
        ;;
esac
