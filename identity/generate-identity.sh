#!/bin/bash
# generate-identity.sh - Standalone identity generator
# Usage: generate-identity.sh
# Called by mega-sync.sh 'identity' command, or standalone

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
DOTFILES_DIR="$(dirname "$SCRIPT_DIR")"

# Source detect_node from mega-sync.sh
source <(sed -n '/^detect_node()/,/^}/p' "$DOTFILES_DIR/mega-sync.sh")

detect_node

echo "=== Generating identity for node $NODE ==="

tpl_dir="$DOTFILES_DIR/identity"
if [ ! -d "$tpl_dir" ]; then
    echo "  No identity templates found. Run 'mega-sync pull' first."
    exit 1
fi

# Render Hermes identity
hermes_tpl="$tpl_dir/hermes-$NODE.template.md"
if [ -f "$hermes_tpl" ]; then
    sed -e "s/{{NODE}}/$NODE/g" -e "s/{{NODE_NAME}}/$NODE_NAME/g" \
        -e "s/{{NODE_ROLE}}/$NODE_ROLE/g" -e "s/{{LUBAN_NAME}}/$LUBAN_NAME/g" \
        -e "s/{{CLOUD_ROLE}}/$CLOUD_ROLE/g" \
        "$hermes_tpl" > "$HERMES_DIR/IDENTITY.md"
    cp "$HERMES_DIR/IDENTITY.md" "$HERMES_DIR/SOUL.md"
    echo "  Generated $HERMES_DIR/IDENTITY.md and SOUL.md"
else
    echo "  No template for node $NODE at $hermes_tpl"
fi

# Render Claude Code identity
cloud_tpl="$tpl_dir/cloud-$NODE.template.md"
if [ -f "$cloud_tpl" ]; then
    sed -e "s/{{NODE}}/$NODE/g" -e "s/{{NODE_NAME}}/$NODE_NAME/g" \
        -e "s/{{NODE_ROLE}}/$NODE_ROLE/g" -e "s/{{LUBAN_NAME}}/$LUBAN_NAME/g" \
        -e "s/{{CLOUD_ROLE}}/$CLOUD_ROLE/g" \
        "$cloud_tpl" > "$HERMES_DIR/IDENTITY_CLOUD.md"
    echo "  Generated $HERMES_DIR/IDENTITY_CLOUD.md"
fi
