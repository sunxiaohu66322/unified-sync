---
name: "llm-wiki"
description: "LLM Wiki知识库 — Karpathy模式持久化知识编译，ingest/query/lint/compile四操作，Phoenix记忆结构化前端"
version: "3.4.0"
tags: ["knowledge", "wiki", "obsidian", "phoenix"]
---

# LLM Wiki Skill — Hermes Adaptation

## Overview

A persistent, interlinked markdown knowledge base at `~/wiki/llm-wiki/` based on Karpathy's LLM Wiki pattern. Unlike RAG (which rediscovers per query), the wiki compiles knowledge once and keeps it current with cross-references, contradiction flagging, and synthesis.

**Triggers**: 加到wiki, ingest this, ask the wiki, lint wiki, compile wiki, 清理wiki, 归档到知识库, save to wiki, search my notes, 检索知识库, 记住, 加入记忆, 记下来, 记住这个, 别忘了, 记一下

## Boundary: Wiki vs Phoenix Memory

|| Store | Location | Contains ||
||---|---|---|---|
|| **Wiki** | `~/wiki/llm-wiki/` | Durable research knowledge — papers, concepts, entities, comparisons |
|| **Phoenix L1** | `~/.hermes/phoenix/data/memory/facts.json` | Real-time facts (auto-written by Memory Steward) |
|| **Phoenix L2** | `~/.hermes/phoenix/data/memory_l2.json` | Categorized memories (4 buckets) |
|| **Hermes MEMORY** | `~/.hermes/memories/MEMORY.md` | System prompt context (L0) |

### Dual-Write Rule (记住 = Wiki + Phoenix)

When the user says "记住", "加入记忆", "记下来", "记住这个", "别忘了", "记一下":

1. **Write to Phoenix L1** — via memory tool (action=add, target=memory) for real-time fact recall
2. **Write to Wiki** — execute ingest flow (create/update entity/concept page, add wikilinks, update index)
3. **Both happen automatically** — user says "记住" once, both stores get updated

Content routing within dual-write:
- Behavioral rules / preferences / corrections → Hermes MEMORY (L0) + Wiki entity page
- Real-time facts / events / state → Phoenix L1 + Wiki entity/concept page
- Research knowledge / concepts / comparisons → Wiki (primary) + Phoenix L1 (summary fact)

> The user should never need to specify which store. "记住" means both.

## Orientation: Read First (Every Session)

Before any ingest/query/lint, read in order:
1. `~/wiki/llm-wiki/SCHEMA.md` — domain, conventions, tag taxonomy
2. `~/wiki/llm-wiki/index.md` — what pages exist
3. Last 2-3 days from `~/wiki/llm-wiki/log/` — recent activity

> Skipping orientation causes duplicate pages, missed cross-references, tag sprawl.

## Directory Structure

```
~/wiki/                          ← Obsidian vault root
+-- llm-wiki/                    ← This skill operates here
    +-- SCHEMA.md                ← READ FIRST
    +-- index.md                 ← Content catalog
    +-- _pending.md              ← Wiki Steward suggestions
    +-- log/YYYYMMDD.md          ← Per-day action log
    +-- raw/                     ← Immutable (chmod 444)
    |   +-- articles/papers/transcripts/assets/refs/
    +-- entities/                ← People, orgs, products, models
    +-- concepts/                ← Topics, techniques, methods
    +-- comparisons/             ← Side-by-side analyses
    +-- queries/                 ← Filed query answers
    +-- _archive/                ← Superseded content
```

## Required Frontmatter

```yaml
---
title: Page Title
created: YYYY-MM-DD
updated: YYYY-MM-DD
type: entity | concept | comparison | query
tags: [from SCHEMA taxonomy]
sources: [raw/papers/source-name.md]
relations:                    # Optional: typed relations in frontmatter only
  depends_on: [[other-page]]
---
```

**Relation types** go in frontmatter `relations` field, NOT in wikilink syntax (preserves Obsidian compatibility).

## Core Operations

### 1. Ingest — Add Source to Wiki (Dual-Write)

When triggered by "记住/加入记忆/记下来" (dual-write) OR "加到wiki/ingest this" (wiki-only):

1. **Determine scope**: dual-write trigger → also write to Phoenix; wiki-only trigger → skip Phoenix
2. **Capture raw source** (web_extract → raw/, or reference L1 facts). Before writing to raw/: `chmod 755 ~/wiki/llm-wiki/raw`; after: `chmod 555 ~/wiki/llm-wiki/raw` (use trap to ensure restore on failure)
3. Read index.md + search for related pages
4. Check _pending.md for Wiki Steward suggestions
5. **De-duplicate**: if a page for this concept already exists, UPDATE it instead of creating a new one
6. Write/update wiki pages (every page >=2 outbound wikilinks)
7. Update index.md under correct section
8. Log to log/YYYYMMDD.md
9. Clear corresponding entries from _pending.md
10. **If dual-write**: also write to Phoenix L1 via memory tool (action=add, target=memory). If Wiki write failed, L1 still proceeds (L1 is safety net). Failed Wiki writes logged to `~/wiki/llm-wiki/_failed_writes.json` for retry.
11. **If dual-write + behavioral**: also update Hermes MEMORY L0 if it's a rule/preference/correction
12. **L0 capacity check**: if MEMORY L0 is near 2300 chars, compress or migrate older entries to L1/Wiki first

### 2. Query — Answer from Wiki

1. Read index.md
2. search_files for key terms (if 100+ pages)
3. Read relevant pages
4. Synthesize with citations: "Based on [[lora]] and [[peft]]..."
5. File substantial answers in queries/ or comparisons/

**Query routing**: "What is X?" → Wiki first + L1 supplement. "X latest?" → L1 only.

### 3. Lint — Audit Wiki Health

```bash
python3 ~/.hermes/skills/ecommerce/llm-wiki/scripts/wiki_lint.py
```

Checks: dead links, orphans, incomplete frontmatter, low outbound links, empty sections, stale index.

### 4. Compile — Restructure Wiki

1. Read all pages, identify clusters
2. Propose plan to user
3. Split oversized pages (>1200 words) into subdirectories
4. Merge overlapping pages
5. Archive superseded content to _archive/
6. Update index.md and all affected wikilinks

## Wiki Steward Integration

Daily cron (08:00) scans Phoenix L1 for new facts → generates suggestions in _pending.md. Hermes checks _pending.md at session start and prompts user if pending items exist. Steward does NOT write wiki pages directly.

## Git Version Control

Daily cron (23:00) auto-commits. Wiki directory is a git repo with full history.

## Session Start Checklist (MANDATORY)

At the start of EVERY conversation, before answering the user's question:
1. Read `~/wiki/llm-wiki/_pending.md` — if it has pending suggestions, inform the user
2. When the user asks about a concept/entity that exists in the wiki, read the relevant page first
3. When answering "What is X?" type questions, check wiki before relying only on L1

> This is not optional. The wiki only compounds value if Hermes actively uses it.

## Knowledge Graph Integration (ACTIVE)

The Wiki→KG bridge is **active and automated** as of 2026-05-11. Three integration points ensure the KG stays in sync:

### Integration Points

1. **wiki_kg_sync.py** (`scripts/wiki_kg_sync.py`) — Full sync script that:
   - Scans all Wiki page frontmatter for `title`, `type`, `tags` → creates KG entities
   - Parses `relations:` field (e.g. `depends_on: [[hermes-agent]]`) → creates KG edges
   - Extracts `[[wikilinks]]` from page body → creates `mentions` edges (capped at 10/page)
   - Deduplicates using `src|rel|dst` edge keys
   - Supports `--dry-run` and `--stats` flags
   - Run manually: `python3 scripts/wiki_kg_sync.py`

2. **memory_tool._sync_to_kg()** — Called automatically when `_spill_overflow()` writes a Wiki page, ensuring every L0→Wiki spill also updates the KG. Best-effort with try/except (failure doesn't block spill).

3. **Wiki Steward** — After each daily scan (08:00 cron), calls `wiki_kg_sync.py` to sync any new/updated pages.

### KG File Location

| File | Format | Status |
|---|---|---|
| `~/.hermes/phoenix/data/memory/self_wiring_kg.json` | `{entities: [{id, type, name, props}], relations: [{src, rel, dst}]}` | 24 entities, 70 edges, 0 orphans (2026-05-11) |

### KG Entity ID Convention

- Entity ID = Wiki page filename stem (e.g. `entities/doudian-business.md` → `doudian-business`)
- Wikilink targets are lowercased and spaces replaced with hyphens for matching
- L0 pointer `→Wiki[[page-name]]` must match the entity ID (not the Chinese title)

### Cron Jobs

| Job | Schedule | Action |
|---|---|---|
| wiki-steward-daily | 08:00 | Scan L1 for new facts → `_pending.md` + KG sync |
| wiki-git-autosave | 23:00 | `git add -A && git commit` in Wiki directory |

## Pitfalls

- **Never modify raw/ files** — corrections go in wiki pages
- **Frontmatter relations must use YAML list format** — Each relation target on its own line with `-` prefix:
  ```yaml
  relations:
    depends_on:
      - "[[hermes-agent]]"
      - "[[phoenix-memory]]"
  ```
  WRONG (causes KG parsing to treat entire string as one target): `depends_on: [[hermes-agent], [phoenix-memory]]`
  The wiki_kg_sync.py script parses frontmatter with regex and expects one `[[target]]` per line.
- **Never treat Wiki as fact source** — L1 is authoritative for real-time facts
- **Never skip orientation** — causes duplicate pages and tag sprawl
- **Check _pending.md before creating new pages** — may already have suggestions from Wiki Steward
- **L0 MEMORY is capped at 2300 chars** — dual-writing behavioral rules to L0 may fail if full. Check capacity first; if full, compress existing entries by migrating stable facts to Wiki pages and replacing L0 entries with short pointers like `→Wiki[[page-name]]`. This pattern preserves the link while freeing L0 space. Example: `【浏览器架构V6】VNC:1=5901...` → `【浏览器架构V6】→Wiki[[browser-architecture]]`
- **Overflow pages MUST go in entities/ or concepts/ subdirectories** — NEVER write overflow Wiki pages to the root `~/wiki/llm-wiki/` directory. Root is for index.md, SCHEMA.md, _pending.md only. Overflow pages placed in root become orphans invisible to the KG and lint.
- **Dedup before creating overflow pages** — Before creating a new Wiki page from L0 overflow, check if a page already exists in entities/ or concepts/ for the same topic. If it does, MERGE the overflow content into the existing page instead of creating a duplicate. Duplicate pages fragment knowledge and break wikilink resolution.
- **L0 pointer format must match actual Wiki filename** — When creating `→Wiki[[page-name]]` pointers, the page-name MUST match the actual filename (without .md) in the Wiki directory. E.g. if the file is `entities/doudian-business.md`, the pointer is `→Wiki[[doudian-business]]`, NOT `→Wiki[[抖店账号]]`. Mismatched pointers make read_pointer_detail() fail.
- **Watchdog is disabled** — Gateway is managed by systemd (hermes-gateway.service, enabled+active, Restart=on-failure). The old watchdog_override.py was buggy (flock crash loop, 53835 restarts) and redundant. Do NOT re-enable watchdog.
- **Gateway runs via systemd** — `systemctl is-active hermes-gateway.service` should return `active`. If not, `sudo systemctl start hermes-gateway.service`. Cron scheduler runs inside the gateway process.
- **Dual-write is fire-and-forget for the user** — never ask "should I also save to Wiki/L1?", just do both. The user said "记住" once, that's the only signal needed

## References

- `references/architecture-mapping.md` — LLM Wiki three-layer model ↔ Phoenix memory mapping, dual-write design decisions, capacity constraints
- `references/wiki-kg-bridge-gap.md` — Wiki→KG bridge gap analysis (2026-05-11): current KG state, cleanup performed, what needs building