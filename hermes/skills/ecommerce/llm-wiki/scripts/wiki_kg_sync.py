#!/usr/bin/env python3
"""Wiki->KG sync: extract entities/relations from Wiki frontmatter into knowledge graph.

v2.0 fixes (2026-05-12):
- Atomic write: tempfile + os.replace (no torn writes)
- Advisory lock: fcntl.flock around entire read-modify-write cycle (no lost updates)
- Soft-delete tombstone: deleted_relations list + periodic purge (no unbounded growth)
- Periodic full-rebuild option: --full-rebuild bypasses incremental logic
"""

import json, re, sys, os, fcntl
from pathlib import Path
from collections import defaultdict
from datetime import datetime

WIKI_DIR = Path.home() / "wiki" / "llm-wiki"
KG_FILE = Path.home() / ".hermes" / "phoenix" / "data" / "memory" / "self_wiring_kg.json"
LOCK_FILE = KG_FILE.with_suffix(".lock")
PURGE_THRESHOLD = 200
PURGE_KEEP = 50

# ─── 原有的辅助函数（不变） ───────────────────────────────────────────────

def parse_frontmatter(content):
    fm_match = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
    if not fm_match:
        return {}
    fm_text = fm_match.group(1)
    result = {}
    in_relations = False
    for line in fm_text.split('\n'):
        m = re.match(r'^(\w+):\s*(.*)', line)
        if m:
            key, val = m.group(1), m.group(2).strip()
            if key == 'relations':
                result['relations'] = {}
                in_relations = True
                if val:
                    links = re.findall(r'\[\[([^\]]+)\]\]', val)
                    if links:
                        result['relations']['related'] = links
                continue
            in_relations = False
            if val:
                if val.startswith('[') and val.endswith(']'):
                    result[key] = re.findall(r'[^\[\],\s]+', val)
                else:
                    result[key] = val
            else:
                result[key] = None
            continue
        if in_relations:
            rm = re.match(r'^\s+(\w+):\s*(.*)', line)
            if rm:
                rel_key, val = rm.group(1), rm.group(2).strip()
                links = re.findall(r'\[\[([^\]]+)\]\]', val)
                if 'relations' not in result:
                    result['relations'] = {}
                result['relations'][rel_key] = links if links else (val if val else [])
    return result

def extract_wikilinks(content):
    body = re.sub(r'^---\n.*?\n---', '', content, flags=re.DOTALL)
    links = re.findall(r'\[\[([^\]]+)\]\]', body)
    seen = set()
    return [l for l in links if l not in seen and not seen.add(l)]

def page_name_to_entity_id(name):
    return Path(name).stem

def wikilink_to_entity_id(link):
    return link.lower().replace(' ', '-')

# ─── v2.0 核心修复 ──────────────────────────────────────────────────────

def load_kg():
    if KG_FILE.exists():
        return json.loads(KG_FILE.read_text())
    return {"entities": [], "relations": [], "deleted_relations": []}

def save_kg_atomic(kg):
    """原子写入：临时文件 + os.replace，确保文件永不损坏。"""
    KG_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = KG_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(kg, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(str(tmp), str(KG_FILE))

def _sync_incremental():
    """增量合并（带锁）：保留现有数据，追加Wiki新实体/关系，软删除消失的边。"""
    kg = load_kg()
    if "deleted_relations" not in kg:
        kg["deleted_relations"] = []

    existing_entities = {e["id"]: e for e in kg["entities"]}
    deleted_edges = {f"{r['src']}|{r['rel']}|{r['dst']}"
                     for r in kg.get("deleted_relations", [])}
    existing_edges = {}
    for r in kg["relations"]:
        key = f"{r['src']}|{r['rel']}|{r['dst']}"
        existing_edges[key] = r
        deleted_edges.discard(key)  # 复活：Wiki重新出现，从墓碑移除

    new_entities = 0
    new_edges = 0
    stats = defaultdict(int)

    for md in sorted(WIKI_DIR.rglob("*.md")):
        if md.name.startswith("_") or md.name in ("SCHEMA.md", "index.md"):
            continue
        rel_path = md.relative_to(WIKI_DIR)
        content = md.read_text(encoding="utf-8")
        fm = parse_frontmatter(content)
        if not fm.get("title"):
            continue
        entity_id = page_name_to_entity_id(str(rel_path))
        entity_type = fm.get("type", "concept")
        entity_name = fm.get("title", entity_id)
        if entity_id not in existing_entities:
            entity = {
                "id": entity_id, "type": entity_type, "name": entity_name,
                "props": {"wiki_page": str(rel_path), "tags": fm.get("tags", []),
                           "created": fm.get("created", ""), "updated": fm.get("updated", ""),
                           "synced_at": datetime.now().isoformat()},
            }
            kg["entities"].append(entity)
            existing_entities[entity_id] = entity
            new_entities += 1
            stats[entity_type] += 1
        else:
            existing_entities[entity_id]["props"].update(
                {"wiki_page": str(rel_path), "tags": fm.get("tags", []),
                 "updated": fm.get("updated", ""), "synced_at": datetime.now().isoformat()})

        fm_relations = fm.get("relations", {})
        if isinstance(fm_relations, dict):
            for rel_type, targets in fm_relations.items():
                if not isinstance(targets, list):
                    targets = [targets]
                for target in targets:
                    if not target or not isinstance(target, str):
                        continue
                    target_id = wikilink_to_entity_id(target)
                    edge_key = f"{entity_id}|{rel_type}|{target_id}"
                    if edge_key not in existing_edges:
                        # 复活：若边在墓碑中，移除墓碑
                        kg["deleted_relations"] = [
                            r for r in kg["deleted_relations"]
                            if not (r["src"] == entity_id and r["rel"] == rel_type and r["dst"] == target_id)
                        ]
                        deleted_edges.discard(edge_key)
                        kg["relations"].append({"src": entity_id, "rel": rel_type, "dst": target_id})
                        existing_edges[edge_key] = kg["relations"][-1]
                        new_edges += 1

        body_links = extract_wikilinks(content)
        for link in body_links[:10]:
            target_id = wikilink_to_entity_id(link)
            if target_id == entity_id:
                continue
            edge_key = f"{entity_id}|mentions|{target_id}"
            if edge_key not in existing_edges and edge_key not in deleted_edges:
                kg["relations"].append({"src": entity_id, "rel": "mentions", "dst": target_id})
                existing_edges[edge_key] = kg["relations"][-1]
                new_edges += 1

    # 软删除：Wiki中不再出现的旧边 → 移入墓碑
    wiki_entity_ids = {page_name_to_entity_id(str(md.relative_to(WIKI_DIR)))
                       for md in WIKI_DIR.rglob("*.md")
                       if not md.name.startswith("_") and md.name not in ("SCHEMA.md", "index.md")}
    surviving_relations = []
    tombstoned = 0
    for r in kg["relations"]:
        if r["src"] not in wiki_entity_ids or r["dst"] not in wiki_entity_ids:
            key = f"{r['src']}|{r['rel']}|{r['dst']}"
            if key not in deleted_edges:
                kg["deleted_relations"].append(r)
                deleted_edges.add(key)
                tombstoned += 1
        else:
            surviving_relations.append(r)
    kg["relations"] = surviving_relations

    # Periodic purge：deleted_relations超过阈值时压缩
    if len(kg.get("deleted_relations", [])) > PURGE_THRESHOLD:
        kept = kg["deleted_relations"][-PURGE_KEEP:]
        purged = len(kg["deleted_relations"]) - len(kept)
        kg["deleted_relations"] = kept
        print(f"  [purge] removed {purged} old tombstones, kept {PURGE_KEEP}")

    print(f"Wiki->KG (incremental): +{new_entities} entities, +{new_edges} edges, +{tombstoned} tombstoned "
          f"-> total {len(kg['entities'])} entities, {len(kg['relations'])} relations, "
          f"{len(kg.get('deleted_relations', []))} tombstones")
    return kg

def _sync_full_rebuild():
    """全量重建：清空KG，从Wiki完全重新构建（消除累积的脏数据）。"""
    kg = {"entities": [], "relations": [], "deleted_relations": []}
    entity_map = {}
    new_entities = 0
    new_edges = 0
    stats = defaultdict(int)

    for md in sorted(WIKI_DIR.rglob("*.md")):
        if md.name.startswith("_") or md.name in ("SCHEMA.md", "index.md"):
            continue
        rel_path = md.relative_to(WIKI_DIR)
        content = md.read_text(encoding="utf-8")
        fm = parse_frontmatter(content)
        if not fm.get("title"):
            continue
        entity_id = page_name_to_entity_id(str(rel_path))
        entity_type = fm.get("type", "concept")
        entity_name = fm.get("title", entity_id)
        entity = {
            "id": entity_id, "type": entity_type, "name": entity_name,
            "props": {"wiki_page": str(rel_path), "tags": fm.get("tags", []),
                       "created": fm.get("created", ""), "updated": fm.get("updated", ""),
                       "synced_at": datetime.now().isoformat(), "rebuilt": True},
        }
        kg["entities"].append(entity)
        entity_map[entity_id] = entity
        new_entities += 1
        stats[entity_type] += 1

        fm_relations = fm.get("relations", {})
        if isinstance(fm_relations, dict):
            for rel_type, targets in fm_relations.items():
                if not isinstance(targets, list):
                    targets = [targets]
                for target in targets:
                    if not target or not isinstance(target, str):
                        continue
                    target_id = wikilink_to_entity_id(target)
                    kg["relations"].append({"src": entity_id, "rel": rel_type, "dst": target_id})
                    new_edges += 1

        body_links = extract_wikilinks(content)
        for link in body_links[:10]:
            target_id = wikilink_to_entity_id(link)
            if target_id == entity_id:
                continue
            kg["relations"].append({"src": entity_id, "rel": "mentions", "dst": target_id})
            new_edges += 1

    print(f"Wiki->KG (full rebuild): +{new_entities} entities, +{new_edges} edges "
          f"-> total {len(kg['entities'])} entities, {len(kg['relations'])} relations")
    return kg

def sync_wiki_to_kg(dry_run=False, full_rebuild=False):
    """带文件锁的同步入口：防止多进程并发写入丢失更新。"""
    KG_FILE.parent.mkdir(parents=True, exist_ok=True)
    lock_fd = open(LOCK_FILE, "a")
    fcntl.flock(lock_fd.fileno(), fcntl.LOCK_EX)
    try:
        if full_rebuild:
            kg = _sync_full_rebuild()
        else:
            kg = _sync_incremental()
        print(f"Saved to {KG_FILE}")
        if dry_run:
            print("[DRY RUN]")
            return None
        save_kg_atomic(kg)
        return kg
    finally:
        fcntl.flock(lock_fd.fileno(), fcntl.LOCK_UN)
        lock_fd.close()

def show_stats():
    kg = load_kg()
    print(f"KG: {len(kg['entities'])} entities, {len(kg['relations'])} relations, "
          f"{len(kg.get('deleted_relations', []))} tombstones")
    tc = defaultdict(int)
    for e in kg["entities"]:
        tc[e["type"]] += 1
    for t, c in sorted(tc.items(), key=lambda x: -x[1]):
        print(f"  {t}: {c}")
    rc = defaultdict(int)
    for r in kg["relations"]:
        rc[r["rel"]] += 1
    for t, c in sorted(rc.items(), key=lambda x: -x[1]):
        print(f"  {t}: {c}")

if __name__ == "__main__":
    if "--stats" in sys.argv:
        show_stats()
    elif "--dry-run" in sys.argv:
        sync_wiki_to_kg(dry_run=True)
    elif "--full-rebuild" in sys.argv:
        sync_wiki_to_kg(full_rebuild=True)
    else:
        sync_wiki_to_kg(dry_run=False)
