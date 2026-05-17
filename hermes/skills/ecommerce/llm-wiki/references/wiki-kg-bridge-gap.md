# Wiki→KG Bridge Gap — Session 2026-05-11

## Problem Discovered

User asked to verify whether the Wiki "串联" (interlinking) system was actually working. It was NOT:

- self_wiring_kg.json: 6 entities, 0 edges (no relationships)
- Wiki pages: 86 wikilinks across 20 pages, but none consumed by KG
- memory_tool.py `_spill_overflow()`: writes Wiki pages, does NOT update KG
- Wiki Steward: scans L1 facts, does NOT extract KG entities/edges
- No ingest script exists (only wiki_steward.py and wiki_lint.py)
- raw/ directory empty — no source data ever ingested

## Cleanup Performed

1. **Migrated 5 overflow pages from root to proper directories**
   - Root-level pages (鲁班subprocess升级方案.md, skills-manage三项目.md, RTK-Token压缩器.md, 抖店账号.md, 记忆层级.md) were orphans
   - Content merged into existing formal pages in entities/ and concepts/
   - Duplicate pages deleted

2. **Fixed L0 pointer targets**
   - `→Wiki[[记忆层级]]` → `→Wiki[[memory-steward]]`
   - `→Wiki[[skills-manage三项目]]` → `→Wiki[[skill-hub]]`
   - `→Wiki[[RTK-Token压缩器]]` → `→Wiki[[rtk-token-compressor]]`
   - `→Wiki[[抖店账号]]` → `→Wiki[[doudian-business]]`
   - `→Wiki[[鲁班拦截V3-2026-05-11]]` (auto-created by _spill_overflow, correct)
   - `→Wiki[[远程控制方案V2-2026-05-11]]` (auto-created by _spill_overflow, correct)

3. **Configured cron jobs**
   - wiki-steward-daily: 08:00 daily, scans L1 → _pending.md
   - wiki-git-autosave: 23:00 daily, git commit wiki changes

4. **Ran Wiki Steward** — discovered 4 new facts in 3 clusters

5. **Triggered L0 overflow** — L0 went from 88% → 64%

## KG File Inventory

| File | Path | Format | Status |
|---|---|---|---|
| self_wiring_kg.json | ~/.hermes/phoenix/data/memory/ | `{entities: [{id,type,name,props}], edges: []}` | 6 entities, 0 edges |
| knowledge_graph.json | ~/.hermes/phoenix/data/memory/ | `{entities: {name: {type,properties}}, relations: [{source,target,type}]}` | NOT CREATED |
| knowledge_graph.py | ~/.hermes/phoenix/memory/ | Python class KnowledgeGraph | EXISTS, never called |

## What Still Needs Building

1. **Frontmatter→KG sync script**: Parse Wiki page frontmatter `relations` → call KG.add_entity()/add_relation()
2. **_spill_overflow KG integration**: When creating Wiki pointer, also update KG
3. **Wiki Steward KG enrichment**: Extract entities from L1 fact clusters → KG
4. **ingest script**: Process _pending.md items into proper Wiki pages with frontmatter

## Key Lesson

The user considers Wiki's "串联" (interlinking) capability as its PRIMARY value, not just storage. A Wiki that stores pages but doesn't connect them via KG is essentially a flat file system. The KG bridge is the difference between "wiki as dump" and "wiki as knowledge graph".
