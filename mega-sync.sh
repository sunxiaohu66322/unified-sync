#!/bin/bash
# mega-sync.sh - Unified bidirectional sync for Hermes + Claude Code
# Usage: mega-sync {sync|push|pull|status|report|identity|apply-settings}
#
# Syncs: Claude skills/hooks/commands/memory/projects/agents/rules/CLAUDE.md/RTK.md
#        Hermes skills/hooks/plugins/memories/phoenix/luban/HERMES.md/USER.md
# Templates: identity templates + settings templates (rendered per-node)
# Not synced: settings.json, config.yaml, auth, .env, SOUL.md, IDENTITY.md (local)

REPO_URL="https://github.com/sunxiaohu66322/unified-sync.git"
DOTFILES_DIR="$HOME/dotfiles/unified-sync"

# ── Node detection ──

detect_node() {
    local host=$(hostname)
    if [[ "$host" == *"sun"* ]] || [[ "$host" == *"194"* ]] || [[ "$host" == *"no1"* ]]; then
        NODE=1; NODE_NAME="爱马仕1号"; NODE_ROLE="主系统"
        LUBAN_NAME="鲁班1号"; CLOUD_ROLE="Claude Code 1号"
        CLAUDE_DIR="$HOME/.claude"; HERMES_DIR="$HOME/.hermes"
        BASH_CMD="bash"; HOOK_PREFIX=""
    else
        NODE=3; NODE_NAME="爱马仕3号"; NODE_ROLE="工具节点"
        LUBAN_NAME="鲁班3号"; CLOUD_ROLE="Cloud（鲁班）"
        # Windows: detect .claude and .hermes on C: or D:
        CLAUDE_DIR=$(detect_dir ".claude")
        HERMES_DIR=$(detect_dir ".hermes")
        BASH_CMD="C:/Git/usr/bin/bash.exe"; HOOK_PREFIX="C:/Git/usr/bin/bash.exe "
    fi
    export NODE NODE_NAME NODE_ROLE LUBAN_NAME CLOUD_ROLE CLAUDE_DIR HERMES_DIR BASH_CMD HOOK_PREFIX
}

detect_dir() {
    local name="$1"
    if [ -f "$HOME/$name/config.yaml" ] || [ -f "$HOME/$name/settings.json" ]; then
        echo "$HOME/$name"; return
    fi
    for d in /c /d; do
        local c="$d/Users/Administrator/$name"
        if [ -f "$c/config.yaml" ] || [ -f "$c/settings.json" ]; then
            echo "$c"; return
        fi
    done
    echo "$HOME/$name"
}

# ── File sync (tar-based, cross-platform, fast) ──

sync_dir() {
    local src="$1" dst="$2"; shift 2; local excl="$*"
    [ ! -d "$src" ] && return 1
    mkdir -p "$dst"
    # Build tar exclude args
    local tar_excl=""
    for e in $excl; do tar_excl="$tar_excl --exclude=$e"; done
    # Remove items in dst not in src (skip excluded)
    for item in "$dst"/*; do
        [ -e "$item" ] || continue
        local b=$(basename "$item"); local skip=0
        for e in $excl; do [[ "$b" == $e ]] && skip=1 && break; done
        [ $skip -eq 1 ] && continue
        [ ! -e "$src/$b" ] && rm -rf "$item"
    done
    # Copy src to dst using tar pipe (fast, preserves structure)
    (cd "$src" && tar cf - $tar_excl .) 2>/dev/null | (cd "$dst" && tar xf -)
}

# ── File sync with timestamp check (newer wins) ──

sync_dir_newer() {
    local src="$1" dst="$2"; shift 2; local excl="$*"
    [ ! -d "$src" ] && return 1
    mkdir -p "$dst"
    # Remove items in dst not in src (skip excluded)
    for item in "$dst"/*; do
        [ -e "$item" ] || continue
        local b=$(basename "$item"); local skip=0
        for e in $excl; do [[ "$b" == $e ]] && skip=1 && break; done
        [ $skip -eq 1 ] && continue
        [ ! -e "$src/$b" ] && rm -rf "$item"
    done
    # Copy only if src is newer than dst
    for item in "$src"/*; do
        [ -e "$item" ] || continue
        local b=$(basename "$item"); local skip=0
        for e in $excl; do [[ "$b" == $e ]] && skip=1 && break; done
        [ $skip -eq 1 ] && continue
        local dst_item="$dst/$b"
        if [ -d "$item" ]; then
            sync_dir_newer "$item" "$dst_item" $excl
        else
            # Only copy if src is newer than dst (or dst doesn't exist)
            if [ ! -e "$dst_item" ] || [ "$item" -nt "$dst_item" ]; then
                cp "$item" "$dst_item"
            fi
        fi
    done
}

# ── Init ──

init_repo() {
    if [ ! -d "$DOTFILES_DIR/.git" ]; then
        echo "=== Initializing unified sync repo ==="
        mkdir -p "$DOTFILES_DIR"
        git clone "$REPO_URL" "$DOTFILES_DIR" 2>&1 || {
            cd "$DOTFILES_DIR"
            git init
            git remote add origin "$REPO_URL"
        }
    fi
    cd "$DOTFILES_DIR"
    [ ! -f .gitignore ] && cat > .gitignore << 'GI'
__pycache__/
*.pyc
*.sqlite
*.db
*.lock
*.log
.env
config.json
data/
sessions/
cache/
browser_recordings/
checkpoints/
state.db
GI
    ! git remote get-url origin &>/dev/null && git remote add origin "$REPO_URL"
    git config user.email "sunxiaohu66322@users.noreply.github.com"
    git config user.name "sunxiaohu66322"
}

# ── Collect: local → dotfiles ──

collect_claude() {
    echo "  Collecting Claude Code files..."
    sync_dir "$CLAUDE_DIR/skills" "$DOTFILES_DIR/claude/skills" "__pycache__"
    sync_dir "$CLAUDE_DIR/hooks" "$DOTFILES_DIR/claude/hooks" "__pycache__"
    sync_dir "$CLAUDE_DIR/commands" "$DOTFILES_DIR/claude/commands"
    sync_dir "$CLAUDE_DIR/memory" "$DOTFILES_DIR/claude/memory" "*.db" "*.lock"
    sync_dir "$CLAUDE_DIR/agents" "$DOTFILES_DIR/claude/agents"
    sync_dir "$CLAUDE_DIR/rules" "$DOTFILES_DIR/claude/rules"
    # Project memories
    if [ -d "$CLAUDE_DIR/projects" ]; then
        for proj in "$CLAUDE_DIR/projects"/*/memory; do
            [ -d "$proj" ] || continue
            local proj_name=$(basename $(dirname "$proj"))
            sync_dir "$proj" "$DOTFILES_DIR/claude/projects/$proj_name/memory" "*.db" "*.lock"
        done
    fi
    # Top-level shared files
    for f in CLAUDE.md RTK.md; do
        [ -f "$CLAUDE_DIR/$f" ] && [ ! -L "$CLAUDE_DIR/$f" ] && cp "$CLAUDE_DIR/$f" "$DOTFILES_DIR/claude/$f"
    done
}

collect_hermes() {
    echo "  Collecting Hermes files..."
    sync_dir "$HERMES_DIR/skills" "$DOTFILES_DIR/hermes/skills" "__pycache__"
    sync_dir "$HERMES_DIR/hooks" "$DOTFILES_DIR/hermes/hooks" "__pycache__"
    sync_dir "$HERMES_DIR/plugins" "$DOTFILES_DIR/hermes/plugins" "__pycache__"
    sync_dir "$HERMES_DIR/memories" "$DOTFILES_DIR/hermes/memories" "*.sqlite" "*.lock"
    sync_dir "$HERMES_DIR/phoenix" "$DOTFILES_DIR/hermes/phoenix" "__pycache__" "config.json" "config.json.bak" "data"
    # Luban skill (special handling - it's nested in autonomous-ai-agents)
    if [ -d "$HERMES_DIR/skills/autonomous-ai-agents/luban" ]; then
        sync_dir "$HERMES_DIR/skills/autonomous-ai-agents/luban" "$DOTFILES_DIR/hermes/luban" "__pycache__"
    fi
    # Top-level shared files (skip identity files - those are local)
    for f in HERMES.md USER.md; do
        [ -f "$HERMES_DIR/$f" ] && [ ! -L "$HERMES_DIR/$f" ] && cp "$HERMES_DIR/$f" "$DOTFILES_DIR/hermes/$f"
    done
}

collect_all() {
    echo "=== Collecting all files ==="
    collect_claude
    collect_hermes
    # Copy identity templates and settings templates (they live in the repo)
    echo "  Done."
}

# ── Distribute: dotfiles → local ──

distribute_claude() {
    echo "  Distributing Claude Code files..."
    [ -d "$DOTFILES_DIR/claude/skills" ] && for s in "$DOTFILES_DIR/claude/skills"/*; do
        [ -d "$s" ] || continue; local n=$(basename "$s")
        mkdir -p "$CLAUDE_DIR/skills/$n"; sync_dir_newer "$s" "$CLAUDE_DIR/skills/$n" "__pycache__"
    done
    [ -d "$DOTFILES_DIR/claude/hooks" ] && sync_dir_newer "$DOTFILES_DIR/claude/hooks" "$CLAUDE_DIR/hooks" "__pycache__"
    [ -d "$DOTFILES_DIR/claude/commands" ] && sync_dir_newer "$DOTFILES_DIR/claude/commands" "$CLAUDE_DIR/commands"
    [ -d "$DOTFILES_DIR/claude/memory" ] && sync_dir_newer "$DOTFILES_DIR/claude/memory" "$CLAUDE_DIR/memory" "*.db" "*.lock"
    [ -d "$DOTFILES_DIR/claude/agents" ] && sync_dir_newer "$DOTFILES_DIR/claude/agents" "$CLAUDE_DIR/agents"
    [ -d "$DOTFILES_DIR/claude/rules" ] && sync_dir_newer "$DOTFILES_DIR/claude/rules" "$CLAUDE_DIR/rules"
    # Project memories
    if [ -d "$DOTFILES_DIR/claude/projects" ]; then
        for proj in "$DOTFILES_DIR/claude/projects"/*/memory; do
            [ -d "$proj" ] || continue
            local proj_name=$(basename $(dirname "$proj"))
            mkdir -p "$CLAUDE_DIR/projects/$proj_name/memory"
            sync_dir_newer "$proj" "$CLAUDE_DIR/projects/$proj_name/memory" "*.db" "*.lock"
        done
    fi
    for f in CLAUDE.md RTK.md; do
        [ -f "$DOTFILES_DIR/claude/$f" ] && [ ! -e "$CLAUDE_DIR/$f" -o "$DOTFILES_DIR/claude/$f" -nt "$CLAUDE_DIR/$f" ] && cp "$DOTFILES_DIR/claude/$f" "$CLAUDE_DIR/$f"
    done
}

distribute_hermes() {
    echo "  Distributing Hermes files..."
    [ -d "$DOTFILES_DIR/hermes/skills" ] && for s in "$DOTFILES_DIR/hermes/skills"/*; do
        [ -d "$s" ] || continue; local n=$(basename "$s")
        mkdir -p "$HERMES_DIR/skills/$n"; sync_dir_newer "$s" "$HERMES_DIR/skills/$n" "__pycache__"
    done
    [ -d "$DOTFILES_DIR/hermes/hooks" ] && sync_dir_newer "$DOTFILES_DIR/hermes/hooks" "$HERMES_DIR/hooks" "__pycache__"
    [ -d "$DOTFILES_DIR/hermes/plugins" ] && sync_dir_newer "$DOTFILES_DIR/hermes/plugins" "$HERMES_DIR/plugins" "__pycache__"
    [ -d "$DOTFILES_DIR/hermes/memories" ] && sync_dir_newer "$DOTFILES_DIR/hermes/memories" "$HERMES_DIR/memories" "*.sqlite" "*.lock"
    [ -d "$DOTFILES_DIR/hermes/phoenix" ] && sync_dir_newer "$DOTFILES_DIR/hermes/phoenix" "$HERMES_DIR/phoenix" "__pycache__" "config.json" "data"
    # Luban skill (distribute back to nested location)
    if [ -d "$DOTFILES_DIR/hermes/luban" ]; then
        mkdir -p "$HERMES_DIR/skills/autonomous-ai-agents/luban"
        sync_dir_newer "$DOTFILES_DIR/hermes/luban" "$HERMES_DIR/skills/autonomous-ai-agents/luban" "__pycache__"
    fi
    for f in HERMES.md USER.md; do
        [ -f "$DOTFILES_DIR/hermes/$f" ] && [ ! -L "$HERMES_DIR/$f" ] && [ ! -e "$HERMES_DIR/$f" -o "$DOTFILES_DIR/hermes/$f" -nt "$HERMES_DIR/$f" ] && cp "$DOTFILES_DIR/hermes/$f" "$HERMES_DIR/$f"
    done
}

distribute_all() {
    echo "=== Distributing all files ==="
    distribute_claude
    distribute_hermes
    echo "  Done."
}

# ── Identity generation ──

generate_identity() {
    echo "=== Generating identity for node $NODE ==="
    detect_node
    local tpl_dir="$DOTFILES_DIR/identity"
    if [ ! -d "$tpl_dir" ]; then
        echo "  No identity templates found. Run 'mega-sync pull' first."
        return 1
    fi
    # Render Hermes identity
    local hermes_tpl="$tpl_dir/hermes-$NODE.template.md"
    if [ -f "$hermes_tpl" ]; then
        sed -e "s/{{NODE}}/$NODE/g" -e "s/{{NODE_NAME}}/$NODE_NAME/g" \
            -e "s/{{NODE_ROLE}}/$NODE_ROLE/g" -e "s/{{LUBAN_NAME}}/$LUBAN_NAME/g" \
            -e "s/{{CLOUD_ROLE}}/$CLOUD_ROLE/g" -e "s|{{HERMES_DIR}}|$HERMES_DIR|g" \
            "$hermes_tpl" > "$HERMES_DIR/IDENTITY.md"
        # Also generate SOUL.md (same content, different name for Hermes)
        cp "$HERMES_DIR/IDENTITY.md" "$HERMES_DIR/SOUL.md"
        echo "  Generated $HERMES_DIR/IDENTITY.md and SOUL.md"
    else
        echo "  No template for node $NODE at $hermes_tpl"
    fi
    # Render Claude Code identity (only node 3 has one currently)
    local cloud_tpl="$tpl_dir/cloud-$NODE.template.md"
    if [ -f "$cloud_tpl" ]; then
        sed -e "s/{{NODE}}/$NODE/g" -e "s/{{NODE_NAME}}/$NODE_NAME/g" \
            -e "s/{{NODE_ROLE}}/$NODE_ROLE/g" -e "s/{{LUBAN_NAME}}/$LUBAN_NAME/g" \
            -e "s/{{CLOUD_ROLE}}/$CLOUD_ROLE/g" -e "s|{{HERMES_DIR}}|$HERMES_DIR|g" \
            "$cloud_tpl" > "$HERMES_DIR/IDENTITY_CLOUD.md"
        echo "  Generated $HERMES_DIR/IDENTITY_CLOUD.md"
    fi
}

# ── Settings application ──

apply_settings() {
    echo "=== Applying settings for node $NODE ==="
    detect_node
    local settings_dir="$DOTFILES_DIR/settings"
    if [ ! -d "$settings_dir" ]; then
        echo "  No settings templates found. Run 'mega-sync pull' first."
        return 1
    fi
    # Load node-specific variables
    local node_cfg="$settings_dir/node-$NODE.vars"
    if [ ! -f "$node_cfg" ]; then
        echo "  No node vars for node $NODE at $node_cfg"
        return 1
    fi
    # Source node variables
    source "$node_cfg"
    # Render Claude Code settings
    local claude_tpl="$settings_dir/claude-settings.template.json"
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
    local hermes_tpl="$settings_dir/hermes-config.template.yaml"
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
}

# ── Report ──

sync_report() {
    local ts=$(date '+%Y-%m-%d %H:%M:%S') hn=$(hostname) br=$(git branch --show-current 2>/dev/null || echo main)
    local ls=$(git log -1 --format='%ci' 2>/dev/null || echo "never")
    local la=$(git log --oneline origin/main..HEAD 2>/dev/null | wc -l)
    local ra=$(git log --oneline HEAD..origin/main 2>/dev/null | wc -l)
    echo ""
    echo "╔══════════════════════════════════════════════════════╗"
    echo "║          Unified Sync Report                         ║"
    echo "╚══════════════════════════════════════════════════════╝"
    echo ""
    echo "  Time: $ts   Host: $hn   Node: $NODE ($NODE_NAME)"
    echo "  Branch: $br   Last sync: $ls"
    echo "  Claude: $CLAUDE_DIR   Hermes: $HERMES_DIR"
    echo ""
    echo "  Local ahead: $la   Remote ahead: $ra"
    local nf=$(git status --short | grep '^A' | sed 's/^A  /+/')
    local mf=$(git status --short | grep '^M' | sed 's/^M  /~/')
    local df=$(git status --short | grep '^D' | sed 's/^D  /-/')
    local uf=$(git ls-files --others --exclude-standard | sed 's/^/?/')
    echo "  Changes: $nf $mf $df $uf"
    local tot=$(git ls-files | wc -l)
    local cs=$(git ls-files 'claude/skills/' | wc -l)
    local ch=$(git ls-files 'claude/hooks/' | wc -l)
    local cc=$(git ls-files 'claude/commands/' | wc -l)
    local cm=$(git ls-files 'claude/memory/' | wc -l)
    local hs=$(git ls-files 'hermes/skills/' | wc -l)
    local hh=$(git ls-files 'hermes/hooks/' | wc -l)
    local hp=$(git ls-files 'hermes/plugins/' | wc -l)
    local hm=$(git ls-files 'hermes/memories/' | wc -l)
    local px=$(git ls-files 'hermes/phoenix/' | wc -l)
    local lb=$(git ls-files 'hermes/luban/' | wc -l)
    echo "  Stats: total=$tot claude(skills=$cs hooks=$ch cmds=$cc mem=$cm) hermes(skills=$hs hooks=$hh plugins=$hp mem=$hm phoenix=$px luban=$lb)"
    echo ""
}

# ── Git operations ──

sync_pull() {
    echo "=== Pull ==="
    git fetch origin 2>&1
    pull_result=$(git pull --rebase --autostash origin main 2>&1)
    echo "$pull_result"
    if echo "$pull_result" | grep -q "CONFLICT"; then
        echo "  ⚠ CONFLICT detected! Files with conflicts:"
        git diff --name-only --diff-filter=U 2>/dev/null
        echo "  Resolve conflicts manually, then: git add -A && git rebase --continue"
        return 1
    fi
    distribute_all
}

sync_push() {
    echo "=== Push ==="
    collect_all
    git add -A
    git diff-index --quiet HEAD 2>/dev/null && { echo "  No changes."; return 0; }
    git commit -m "mega-sync from $(hostname) node-$NODE at $(date +%Y-%m-%d_%H:%M:%S)" 2>&1
    pull_result=$(git pull --rebase --autostash origin main 2>&1)
    echo "$pull_result"
    if echo "$pull_result" | grep -q "CONFLICT"; then
        echo "  ⚠ CONFLICT detected! Files with conflicts:"
        git diff --name-only --diff-filter=U 2>/dev/null
        echo "  Resolve conflicts manually, then: git add -A && git rebase --continue && git push origin main"
        return 1
    fi
    git push origin main 2>&1
    echo "  Pushed."
}

sync_sync() {
    echo ""
    echo "╔══════════════════════════════════════════════════════╗"
    echo "║          Unified Bidirectional Sync                  ║"
    echo "╚══════════════════════════════════════════════════════╝"
    echo ""
    detect_node
    init_repo
    sync_pull
    sync_push
    sync_report
}

sync_status() {
    detect_node
    init_repo
    sync_report
}

# ── Main ──

if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    detect_node
    case "${1:-sync}" in
        sync)   sync_sync ;;
        push)   detect_node; init_repo; collect_all; sync_push ;;
        pull)   detect_node; init_repo; sync_pull ;;
        status|report) sync_status ;;
        identity) detect_node; generate_identity ;;
        apply-settings) detect_node; apply_settings ;;
        *) echo "Usage: mega-sync {sync|push|pull|status|identity|apply-settings}"; exit 1 ;;
    esac
fi