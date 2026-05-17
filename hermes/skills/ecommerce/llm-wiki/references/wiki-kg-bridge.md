# Wiki→KG Bridge (wiki_kg_sync.py)

## Overview

Bridge script that syncs Wiki page frontmatter → `self_wiring_kg.json` knowledge graph.
Created 2026-05-11 to fix the "6 entities, 0 edges" dead KG problem.

## Location

`~/.hermes/skills/ecommerce/llm-wiki/scripts/wiki_kg_sync.py`

## How It Works

1. Scans all `.md` files under `~/wiki/llm-wiki/` (recursive, skips `_archive/` and `raw/`)
2. Parses YAML frontmatter using regex (not PyYAML — avoids dependency)
3. Creates KG entities from: `title`, `type`, `tags` fields
4. Creates KG edges from: `relations:` field (typed) and `[[wikilinks]]` in body (mentions)
5. Deduplicates edges using `src|rel|dst` composite key
6. Merges into existing KG (new entities/edges only, doesn't overwrite existing props)

## Entity ID Convention

- ID = Wiki page filename stem (e.g. `entities/doudian-business.md` → `doudian-business`)
- Wikilink targets: lowercased, spaces→hyphens for matching
- L0 pointer `→Wiki[[page-name]]` must match entity ID

## Frontmatter Relations Format

CORRECT (YAML list, one per line):
```yaml
relations:
  depends_on:
    - "[[hermes-agent]]"
    - "[[phoenix-memory]]"
```

WRONG (inline array — parser treats entire string as one target):
```yaml
relations:
  depends_on: [[hermes-agent], [phoenix-memory]]
```

## CLI Usage

```bash
# Normal sync (merge into existing KG)
python3 scripts/wiki_kg_sync.py

# Dry run (show what would change, don't write)
python3 scripts/wiki_kg_sync.py --dry-run

# Stats only
python3 scripts/wiki_kg_sync.py --stats

# Force full rebuild (clear KG first)
python3 scripts/wiki_kg_sync.py --force
```

## Integration Points

1. **memory_tool._sync_to_kg()** — Called after `_spill_overflow()` writes a Wiki page
2. **Wiki Steward** — Called after daily 08:00 scan
3. **Manual** — Run after bulk Wiki edits or frontmatter changes

## Known Issues

- `_spill_overflow()` still writes to Wiki root directory, not entities/ or concepts/
- Body wikilinks capped at 10 per page (avoid noise from link-heavy pages)
- No reverse sync (KG→Wiki) — one-way only

## Stats (2026-05-11)

- 24 entities, 70 edges, 0 orphans, 2 connected components
- Knowledge paths verified: hermes-agent↔luban↔doudian-business→browser-automation→hermes-agent
