#!/usr/bin/env python3
"""Task Tree health check script for cron jobs.
Scans active/archived lineages, daemon status, and generates a compact report.
Usage: python3 scripts/cron-health-check.py
"""
import json, os, subprocess, sys
from datetime import datetime, timezone

BASE_DIR = os.path.expanduser("~/.hermes/task_trees/")
ARCHIVE_DIR = os.path.join(BASE_DIR, "archive")

def count_files(directory, pattern="*.json"):
    if not os.path.isdir(directory):
        return 0
    return len([f for f in os.listdir(directory) if f.endswith(".json")])

def get_latest_lineages(n=3):
    """Return the N most recently modified active lineage files."""
    if not os.path.isdir(BASE_DIR):
        return []
    files = []
    for f in os.listdir(BASE_DIR):
        if f.endswith(".json"):
            path = os.path.join(BASE_DIR, f)
            files.append((os.path.getmtime(path), f, path))
    files.sort(reverse=True)
    results = []
    for mtime, fname, path in files[:n]:
        try:
            with open(path) as fh:
                d = json.load(fh)
            root = d.get("root_task", {})
            nodes = d.get("nodes", [])
            results.append({
                "file": fname[:8] + "...",
                "root_title": root.get("title", "?"),
                "root_status": root.get("status", "?"),
                "node_count": len(nodes),
                "created": d.get("created_at", "?")[:16]
            })
        except Exception:
            results.append({"file": fname[:8] + "...", "error": "parse_failed"})
    return results

def check_daemon():
    """Check if task_tree_daemon is running (cron-safe, no systemctl)."""
    try:
        result = subprocess.run(
            ["ps", "aux"], capture_output=True, text=True, timeout=5
        )
        for line in result.stdout.splitlines():
            if "task_tree_daemon" in line and "grep" not in line:
                parts = line.split()
                return {"running": True, "pid": parts[1]}
        return {"running": False}
    except Exception as e:
        return {"running": "unknown", "error": str(e)}

def main():
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    active = count_files(BASE_DIR)
    archived = count_files(ARCHIVE_DIR)
    daemon = check_daemon()
    latest = get_latest_lineages(3)

    print(f"+-- TaskTree Health Check -----------------+")
    print(f"| Time: {now:<33}|")
    print(f"| Active lineages: {active:<23}|")
    print(f"| Archived: {archived:<29}|")
    print(f"| Daemon: {'running (pid ' + daemon.get('pid','?') + ')' if daemon.get('running') == True else str(daemon.get('running','?')):<27}|")
    print(f"+------------------------------------------+")
    
    if latest:
        print("\nLatest active lineages:")
        for l in latest:
            if "error" in l:
                print(f"  {l['file']} | ERROR: {l['error']}")
            else:
                print(f"  {l['file']} | {l['root_title']} | {l['root_status']} | {l['node_count']} nodes | {l['created']}")
    
    # Flag issues
    issues = []
    if active > 5:
        issues.append(f"High active lineage count ({active}), all likely empty shells")
    if not daemon.get("running"):
        issues.append("Daemon not running!")
    
    if issues:
        print("\n⚠️ Issues:")
        for i in issues:
            print(f"  - {i}")
    
    return 0 if not issues else 1

if __name__ == "__main__":
    sys.exit(main())
