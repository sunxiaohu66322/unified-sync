#!/usr/bin/env python3
"""LLM Wiki Lint — Health check for ~/wiki/llm-wiki/"""

import os, re, sys, glob
from datetime import datetime
from collections import defaultdict

WIKI_PATH = os.environ.get("WIKI_PATH", os.path.expanduser("~/wiki/llm-wiki"))

def find_all_md(base):
    """Find all .md files except raw/ and _archive/"""
    files = []
    for root, dirs, fnames in os.walk(base):
        # Skip raw (read-only) and _archive
        rel = os.path.relpath(root, base)
        if rel.startswith("raw") or rel.startswith("_archive"):
            continue
        for f in fnames:
            if f.endswith(".md") and f != "SCHEMA.md" and f != "_pending.md":
                files.append(os.path.join(root, f))
    return files

def extract_wikilinks(content):
    """Extract [[wikilinks]] from content"""
    return re.findall(r"\[\[([^\]|]+?)\]\]", content)

def extract_frontmatter(content):
    """Extract YAML frontmatter"""
    if not content.startswith("---"):
        return {}
    end = content.find("---", 3)
    if end < 0:
        return {}
    fm_text = content[3:end].strip()
    fm = {}
    for line in fm_text.split("\n"):
        if ":" in line:
            key, val = line.split(":", 1)
            fm[key.strip()] = val.strip()
    return fm

def page_name(filepath, base):
    """Get page name from filepath (without .md)"""
    rel = os.path.relpath(filepath, base)
    return os.path.splitext(rel)[0]

def lint():
    issues = defaultdict(list)
    md_files = find_all_md(WIKI_PATH)
    
    # Build page registry
    pages = {}  # name -> filepath
    for fp in md_files:
        name = page_name(fp, WIKI_PATH)
        pages[name] = fp
    # Also register just the filename (without directory)
    for fp in md_files:
        basename = os.path.splitext(os.path.basename(fp))[0]
        if basename not in pages:
            pages[basename] = fp
    
    # Read index.md
    index_path = os.path.join(WIKI_PATH, "index.md")
    index_content = ""
    if os.path.exists(index_path):
        with open(index_path, "r", encoding="utf-8") as f:
            index_content = f.read()
    
    # Check each page
    inbound = defaultdict(list)  # page -> list of referrers
    for fp in md_files:
        name = page_name(fp, WIKI_PATH)
        basename = os.path.splitext(os.path.basename(fp))[0]
        
        with open(fp, "r", encoding="utf-8") as f:
            content = f.read()
        
        fm = extract_frontmatter(content)
        links = extract_wikilinks(content)
        
        # 1. Dead wikilinks
        for link in links:
            inbound[link].append(name)
            if link not in pages:
                issues["dead_links"].append(f"{name} → [[{link}]] (not found)")
        
        # 2. Incomplete frontmatter
        required = ["title", "created", "updated", "type", "tags"]
        missing = [k for k in required if k not in fm]
        if missing:
            issues["incomplete_fm"].append(f"{name}: missing {missing}")
        
        # 3. Low outbound links (<2)
        if len(links) < 2 and name != "index":
            issues["low_links"].append(f"{name}: {len(links)} outbound links")
        
        # 4. Empty sections
        sections = re.findall(r"^## (.+)$", content, re.MULTILINE)
        for sec in sections:
            # Check if section has content
            pattern = rf"^## {re.escape(sec)}$\n(.*?)(?=^## |$)"
            match = re.search(pattern, content, re.MULTILINE | re.DOTALL)
            if match and len(match.group(1).strip()) < 10:
                issues["empty_sections"].append(f"{name} > {sec}")
    
    # 5. Orphan pages (no inbound links, not in index)
    for name in pages:
        bn = os.path.splitext(os.path.basename(pages[name]))[0]
        if bn not in inbound and name not in index_content and name != "index":
            issues["orphans"].append(name)
    
    # 6. Stale index — pages in index but not on disk, or vice versa
    index_links = extract_wikilinks(index_content)
    for link in index_links:
        if link not in pages:
            issues["stale_index"].append(f"index references [[{link}]] but page not found")
    
    # Print results
    total = sum(len(v) for v in issues.values())
    print(f"\nWiki Lint Report — {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"Pages: {len(md_files)} | Issues: {total}")
    print("=" * 60)
    
    if total == 0:
        print("All checks passed!")
    else:
        for category, items in sorted(issues.items()):
            icon = {"dead_links": "🔴", "orphans": "🟡", "incomplete_fm": "🟡", 
                    "low_links": "🟢", "empty_sections": "🟡", "stale_index": "🔴"}.get(category, "⚪")
            print(f"\n{icon} {category} ({len(items)}):")
            for item in items:
                print(f"  - {item}")
    
    return total

if __name__ == "__main__":
    sys.exit(lint())
