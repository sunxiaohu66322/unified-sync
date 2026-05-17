#!/bin/bash
# Phoenix V4.8 安装脚本（安全版+交互配置）
# ==========================================
# 用法: bash install.sh
# 支持平台: macOS / Linux
# Windows用户: 请用 install.ps1 (PowerShell)

set -euo pipefail

# 平台检测
OS="$(uname -s)"
case "$OS" in
    Darwin)  PLATFORM="macOS";;
    Linux)   PLATFORM="Linux";;
    *)       echo "❌ 不支持的平台: $OS"; echo "请使用 install.ps1 (Windows)"; exit 1;;
esac

echo "Phoenix V4.8 — 检测到平台: $PLATFORM"

PHOENIX_HOME="$HOME/.hermes/phoenix"
SKINS_DIR="$HOME/.hermes/skins"
BIN_DIR="$HOME/bin"

echo ""
echo "========================================"
echo "  Phoenix V4.8 安装程序"
echo "========================================"
echo ""
echo "  本脚本将："
echo "  ✅ 复制Phoenix文件到 ~/.hermes/phoenix/"
echo "  ✅ 安装Phoenix皮肤"
echo "  ✅ 应用配置"
echo "  ✅ 引导配置三方API Key（必需）"
echo "  ✅ 引导配置兜底模型Key（推荐）"
echo "  ❌ 不修改现有记忆/会话数据"
echo ""
read -p "  确认安装? (y/n) " -n 1 -r
echo ""
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "  已取消"
    exit 0
fi

echo ""
echo "📦 [1/6] 备份现有配置..."
BACKUP_DIR="$HOME/.hermes/phoenix_backup_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$BACKUP_DIR"
cp "$HOME/.hermes/config.yaml" "$BACKUP_DIR/" 2>/dev/null || true
cp -r "$PHOENIX_HOME" "$BACKUP_DIR/phoenix" 2>/dev/null || true
echo "  ✅ 备份到: $BACKUP_DIR"

echo ""
echo "📁 [2/6] 复制Phoenix文件..."
mkdir -p "$PHOENIX_HOME"
for f in phoenix.py __init__.py cli.py config.json auto_save.py; do
    cp -f "$f" "$PHOENIX_HOME/" 2>/dev/null || true
done
for f in feature_registry.json auto_fusion.py post_upgrade_hook.sh; do
    cp -f "$f" "$PHOENIX_HOME/" 2>/dev/null || true
done
cp -f install.sh phoenix-fusion phoenix-update-check VERSION.md CLAUDE.md README.md ARCHITECTURE.md "$PHOENIX_HOME/" 2>/dev/null || true
for dir in core router executor memory self_heal integration security adapt sandbox workflow github desktop plugins config skills; do
    cp -r "$dir" "$PHOENIX_HOME/" 2>/dev/null || true
done
chmod +x "$PHOENIX_HOME/auto_fusion.py" "$PHOENIX_HOME/post_upgrade_hook.sh" "$PHOENIX_HOME/phoenix-fusion" "$PHOENIX_HOME/phoenix-update-check" 2>/dev/null || true
echo "  ✅ 文件已复制"

echo ""
echo "🎨 [3/6] 安装Phoenix皮肤..."
mkdir -p "$SKINS_DIR"
cp -f _package_skins/phoenix.yaml "$SKINS_DIR/phoenix.yaml" 2>/dev/null || true
echo "  ✅ 皮肤已安装"

echo ""
echo "⚡ [4/6] 安装快捷命令..."
mkdir -p "$BIN_DIR"
cp -f phoenix-fusion "$BIN_DIR/phoenix-fusion" 2>/dev/null || true
cp -f phoenix-update-check "$BIN_DIR/phoenix-update-check" 2>/dev/null || true
chmod +x "$BIN_DIR/phoenix-fusion" "$BIN_DIR/phoenix-update-check" 2>/dev/null || true
echo "  ✅ 快捷命令已安装"

echo ""
echo "⚙️  [5/6] 应用配置..."
CONFIGS=(
    "display.skin phoenix"
    "display.resume_display full"
    "display.tui_auto_resume_recent true"
    "display.streaming true"
    "display.runtime_footer.enabled true"
    "compression.enabled true"
    "compression.threshold 0.5"
    "compression.target_ratio 0.2"
    "compression.protect_last_n 20"
    "checkpoints.enabled true"
    "checkpoints.max_snapshots 50"
    "checkpoints.retention_days 7"
    "tool_loop_guardrails.warnings_enabled true"
    "tool_loop_guardrails.hard_stop_enabled true"
    "sessions.auto_prune true"
    "sessions.retention_days 90"
    "curator.enabled true"
    "security.redact_secrets false"
    "privacy.redact_pii true"
    "memory.memory_enabled true"
    "memory.user_profile_enabled true"
)
applied=0
for config in "${CONFIGS[@]}"; do
    key=$(echo "$config" | awk '{print $1}')
    value=$(echo "$config" | awk '{print $2}')
    if hermes config set "$key" "$value" 2>/dev/null; then
        ((applied++))
    fi
done
echo "  ✅ 已应用 $applied 项配置"

echo ""
echo "🔑 [6/6] 配置API Key..."
echo ""
echo "  Phoenix需要两个Key才能工作："
echo "  1. 三方路由Key（必需）— 你平时用的AI模型API Key"
echo "  2. 兜底模型Key（推荐）— 三方欠费时自动切换的备用Key"
echo ""

# 配置三方路由Key
echo "  ━━━ 三方路由Key ━━━"
read -p "  请输入你的三方API Provider名称（如 nous-api/openrouter/其他）: " PROVIDER_NAME
read -p "  请输入你的三方API Base URL: " PROVIDER_URL
read -sp "  请输入你的三方API Key: " PROVIDER_KEY
echo ""

if [ -n "$PROVIDER_KEY" ]; then
    # 写入.env文件
    echo "NOUS_API_KEY=$PROVIDER_KEY" >> "$HOME/.hermes/.env"
    echo "  ✅ 三方路由Key已配置"
else
    echo "  ⚠️ 未输入三方Key，跳过（后续可手动配置）"
fi

# 配置兜底模型Key
echo ""
echo "  ━━━ 兜底模型Key ━━━"
echo "  推荐使用小米MiMo官方API（免费额度）"
read -p "  请输入兜底模型Provider名称（如 xiaomi/其他）: " FALLBACK_PROVIDER
read -p "  请输入兜底模型Base URL: " FALLBACK_URL
read -sp "  请输入兜底模型API Key: " FALLBACK_KEY
echo ""

if [ -n "$FALLBACK_KEY" ]; then
    # 写入config.json
    cd "$PHOENIX_HOME"
    python3 -c "
import json
with open('config.json') as f:
    c = json.load(f)
c['router']['primary_model'] = {
    'provider': '$FALLBACK_PROVIDER',
    'model': 'xiaomi/mimo-v2.5',
    'api_key': '$FALLBACK_KEY',
    'base_url': '$FALLBACK_URL',
    'description': '兜底模型，三方欠费时自动切换'
}
with open('config.json', 'w') as f:
    json.dump(c, f, indent=2, ensure_ascii=False)
"
    echo "  ✅ 兜底模型Key已配置"
else
    echo "  ⚠️ 未输入兜底Key，跳过（后续可手动配置）"
fi

echo ""
echo "========================================"
echo "  Phoenix V4.8 安装完成！"
echo "========================================"
echo ""
echo "  下一步："
echo "  1. hermes restart"
echo "  2. phoenix-fusion --report"
echo "  3. hermes setup (配置飞书/微信)"
echo ""
echo "  如需修改Key："
echo "  hermes config set router.primary_model.api_key 新Key"
echo ""
