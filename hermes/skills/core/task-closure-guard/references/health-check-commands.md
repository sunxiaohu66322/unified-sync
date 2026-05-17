# Task Tree Health Check Commands

Quick diagnostic commands for verifying task tree system health.

## 1. Plugin Status

```bash
# Check if plugin is loaded and which version
grep -i 'task-tree-sync' ~/.hermes/logs/agent.log | tail -5

# Verify gateway is running with latest plugin code
ps aux | grep "hermes.*gateway" | grep -v grep
```

## 2. Daemon Status

```bash
# Check daemon process directly (works in all contexts including cron)
ps aux | grep task_tree_daemon | grep -v grep

# Check daemon systemd status (⚠️ fails in cron environment — "Failed to connect to bus: No medium found")
systemctl --user status task-tree-daemon
```

> ⛔ **Pitfall**: `systemctl --user` does NOT work in cron/scheduled job contexts because there's no D-Bus user session. Always use `ps aux | grep` as the primary check; `systemctl --user` is a secondary confirmation for interactive sessions only.

## 3. Lineage Files

```bash
# Count active lineages (non-archive JSON files in base dir)
find ~/.hermes/task_trees/ -maxdepth 1 -name "*.json" -type f | wc -l

# Count archived lineages
ls ~/.hermes/task_trees/archive/*.json 2>/dev/null | wc -l

# List active lineages with details
python3 -c "
import json, glob, os
base = os.path.expanduser('~/.hermes/task_trees/')
for f in glob.glob(os.path.join(base, '*.json')):
    with open(f) as fh:
        d = json.load(fh)
    root = d.get('root_task', {})
    nodes = d.get('nodes', [])
    print(f'{os.path.basename(f)} | {root.get(\"title\",\"?\")} | status={root.get(\"status\",\"?\")} | nodes={len(nodes)} | session={root.get(\"session_id\",\"?\")[:30]}')
"
```

## 4. Find Lineages with Real Task Content

```bash
# Find lineages with >1 node (meaning actual tasks were added beyond root)
python3 -c "
import json, glob, os
base = os.path.expanduser('~/.hermes/task_trees/')
for f in glob.glob(os.path.join(base, '*.json')) + glob.glob(os.path.join(base, 'archive', '*.json')):
    with open(f) as fh:
        d = json.load(fh)
    nodes = d.get('nodes', [])
    if len(nodes) > 1:
        root = d.get('root_task', {})
        print(f'{len(nodes)} nodes | {root.get(\"title\",\"?\")} | {os.path.basename(f)}')
        for n in nodes:
            if n.get('id') != root.get('id'):
                print(f'  └─ {n.get(\"title\",\"?\")} [{n.get(\"status\",\"?\")}]')
"
```

## 5. Non-Cron Lineages (Real User Sessions)

```bash
# Find lineages from actual user sessions (not cron jobs)
python3 -c "
import json, glob, os
base = os.path.expanduser('~/.hermes/task_trees/')
for f in glob.glob(os.path.join(base, '*.json')) + glob.glob(os.path.join(base, 'archive', '*.json')):
    with open(f) as fh:
        d = json.load(fh)
    root = d.get('root_task', {})
    sid = root.get('session_id', '')
    if not sid.startswith('cron_'):
        nodes = d.get('nodes', [])
        print(f'{os.path.basename(f)} | {root.get(\"title\",\"?\")} | session={sid[:25]} | nodes={len(nodes)} | status={root.get(\"status\",\"?\")}')
"
```

## 6. Visibility Status File

```bash
# Check the visibility status file (updated every turn by plugin)
cat ~/.hermes/task_trees/.visibility_status.md
```

## 7. Telegram Connectivity

```bash
# Check if Telegram messaging platform is connected
# (Currently not connected — cronjob push silently fails)
# Requires: hermes messaging setup with Telegram bot
```

## 8. Full System Scan (One-Liner)

```bash
echo "=== Plugin ===" && grep -i 'task-tree-sync' ~/.hermes/logs/agent.log | tail -3 && echo "=== Daemon ===" && systemctl --user status task-tree-daemon 2>&1 | head -5 && echo "=== Active ===" && find ~/.hermes/task_trees/ -maxdepth 1 -name "*.json" -type f | wc -l && echo "=== Archive ===" && ls ~/.hermes/task_trees/archive/*.json 2>/dev/null | wc -l && echo "=== Visibility ===" && cat ~/.hermes/task_trees/.visibility_status.md 2>/dev/null || echo "(no visibility file)"
```

## Known Issues (2026-05-10)

- **Empty shell lineages (accelerating)**: Plugin creates session-bound roots on every session start, but if nobody uses `todo` tool, the lineage stays as 1-node empty shell and gets archived. Archive grew from 40 (05-09) to 222 (05-10) in ~24h. This is by design but means most lineages have no real task content. Consider: empty shells should be deleted on session end, not archived (no information value).
- **Telegram not connected**: `send_message(action='list')` returns "No messaging platforms connected". Cronjob Track B pushes silently fail.
- **Root not auto-completed**: When all child tasks complete, root stays `pending` unless explicitly closed (seen in end-to-end test lineage).
- **systemctl --user fails in cron**: No D-Bus session in cron context. Use `ps aux | grep` instead.
