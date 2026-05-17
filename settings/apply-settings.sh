#!/bin/bash
# apply-settings.sh - Standalone settings renderer
# Usage: apply-settings.sh
# Called by mega-sync.sh 'apply-settings' command, or standalone

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
DOTFILES_DIR="$(dirname "$SCRIPT_DIR")"

# Source detect_node from mega-sync.sh
source <(sed -n '/^detect_node()/,/^}/p' "$DOTFILES_DIR/mega-sync.sh")

detect_node

echo "=== Applying settings for node $NODE ==="

settings_dir="$DOTFILES_DIR/settings"
if [ ! -d "$settings_dir" ]; then
    echo "  No settings templates found. Run 'mega-sync pull' first."
    exit 1
fi

# Load node-specific variables
node_cfg="$settings_dir/node-$NODE.vars"
if [ ! -f "$node_cfg" ]; then
    echo "  No node vars for node $NODE at $node_cfg"
    exit 1
fi

source "$node_cfg"

# Render Claude Code settings
claude_tpl="$settings_dir/claude-settings.template.json"
if [ -f "$claude_tpl" ]; then
    sed -e "s|{{ANTHROPIC_BASE_URL}}|$ANTHROPIC_BASE_URL|g" \
        -e "s|{{ANTHROPIC_AUTH_TOKEN}}|$ANTHROPIC_AUTH_TOKEN|g" \
        -e "s|{{ANTHROPIC_MODEL}}|$ANTHROPIC_MODEL|g" \
        -e "s|{{SMALL_FAST_MODEL}}|$SMALL_FAST_MODEL|g" \
        -e "s|{{SMALL_FAST_BASE_URL}}|$SMALL_FAST_BASE_URL|g" \
        -e "s|{{SMALL_FAST_AUTH_TOKEN}}|$SMALL_FAST_AUTH_TOKEN|g" \
        -e "s|{{BASH_CMD}}|$BASH_CMD|g" \
        -e "s|{{HOOK_PREFIX}}|$HOOK_PREFIX|g" \
        -e "s|{{HERMES_DIR}}|$HERMES_DIR|g" \
        "$claude_tpl" > "$CLAUDE_DIR/settings.json"
    echo "  Applied $CLAUDE_DIR/settings.json"
fi

# Render Hermes config
hermes_tpl="$settings_dir/hermes-config.template.yaml"
if [ -f "$hermes_tpl" ]; then
    sed -e "s|{{HERMES_BASE_URL}}|$HERMES_BASE_URL|g" \
        -e "s|{{HERMES_AUTH_TOKEN}}|$HERMES_AUTH_TOKEN|g" \
        -e "s|{{HERMES_MODEL}}|$HERMES_MODEL|g" \
        -e "s|{{DELEGATION_MODEL}}|$DELEGATION_MODEL|g" \
        -e "s|{{DELEGATION_PROVIDER}}|$DELEGATION_PROVIDER|g" \
        -e "s|{{SMALL_MODEL}}|$SMALL_MODEL|g" \
        -e "s|{{SMALL_BASE_URL}}|$SMALL_BASE_URL|g" \
        -e "s|{{SMALL_AUTH_TOKEN}}|$SMALL_AUTH_TOKEN|g" \
        -e "s|{{HERMES_DIR}}|$HERMES_DIR|g" \
        "$hermes_tpl" > "$HERMES_DIR/config.yaml"
    echo "  Applied $HERMES_DIR/config.yaml"
fi