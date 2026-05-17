# win4r/llm-wiki-claude-skill — Hermes Adapter Reference

Source: https://github.com/win4r/llm-wiki-claude-skill
Author: Chao Qin (win4r), https://www.aivi.fyi/
Blog post: https://www.aivi.fyi/llms/hermes-wiki
Hermes Adapter: adapters/hermes/SKILL.md (v3.0.0)
License: MIT

## Key Conventions Adopted

### Directory Structure
```
~/wiki/                          ← Container (Obsidian vault root)
├── .obsidian/                   ← Shared vault config
├── README.md                    ← Container-level sub-wiki index
└── llm-wiki/                    ← Default sub-wiki
    ├── SCHEMA.md                ← Domain, conventions, tag taxonomy
    ├── index.md                 ← Sectioned content catalog
    ├── log/                     ← Per-day action log (YYYYMMDD.md)
    ├── raw/                     ← Immutable sources
    │   ├── articles/
    │   ├── papers/
    │   ├── transcripts/
    │   ├── assets/
    │   └── refs/                ← Pointer files for large binaries
    ├── entities/
    ├── concepts/
    ├── comparisons/
    ├── queries/
    └── _archive/
```

### Wiki vs Memory Boundary
| Store | Location | Contains |
|-------|----------|----------|
| Wiki | `$WIKI_PATH` | Research knowledge — papers, concepts, entities |
| Hermes MEMORY | `~/.hermes/` | User behaviors, preferences, skills |
| Session | in-memory | Transient task state |

Rule: Learning content → wiki. Behavior/preferences → memory. Never mix.

### Orientation (Every Session)
1. Read `SCHEMA.md` — domain, conventions, tag taxonomy
2. Read `index.md` — what pages exist
3. Read last 2-3 days from `log/` — recent activity

### Page Sizing
- Target: 400-1200 words
- Split when >1200 words into subdirectory with index.md
- Split during compile, not mid-ingest

### Log Convention
One file per day at `log/YYYYMMDD.md`:
```markdown
# 2026-04-23

## [HH:MM] | operation | short description
## [14:30] | ingest | LoRA paper from arXiv
```
Operations: ingest, query, lint, compile, create, update, merge, archive, migrate

### Required Frontmatter
```yaml
---
title: Page Title
created: YYYY-MM-DD
updated: YYYY-MM-DD
type: entity | concept | comparison | query | summary
tags: [from SCHEMA taxonomy only]
sources: [raw/papers/source-name.md]
contradictions: [page-name]  # only if applicable
---
```

### Large Binaries: raw/refs/ Pointer Files
For files >10MB (videos, model weights, datasets), create pointer file instead of copying:
```markdown
---
kind: ref
external_path: /path/to/external/file
size: ~140 GB
---
Description of the external resource. Used by [[related-page]].
```

### Tool Vocabulary Mapping (Hermes)
| Canonical (Claude Code) | Hermes |
|------------------------|--------|
| Read | read_file |
| Write | write_file |
| Edit | apply_patch |
| Grep | search_files(pattern:) |
| Glob | search_files(target: "files") |
| WebFetch | web_extract |
| Bash | execute_code |

### Lint Checks (8 Categories)
1. Orphan pages (no inbound wikilinks)
2. Dead wikilinks (point to non-existent pages)
3. Contradictions (pages with conflicting claims)
4. Missing pages (mentioned but not created)
5. Unlinked mentions (text mentions without wikilinks)
6. Incomplete metadata (missing frontmatter fields)
7. Empty sections (placeholders without content)
8. Stale index (index.md doesn't match actual pages)

### Ingest Rules
- Every page: ≥2 outbound `[[wikilinks]]`
- Tags only from SCHEMA.md taxonomy
- Update >10 pages → ask user first
- One source commonly touches 5-15 wiki pages (compounding effect)

## Differences from Our Implementation

| Feature | win4r Original | Our Adaptation |
|---------|---------------|----------------|
| Wiki path | `~/wiki/llm-wiki/` | Same |
| Sync mechanism | Pure trigger-based | Semi-auto (Wiki Steward + _pending.md) |
| Phoenix integration | None | Explicit L1 query routing, ttl marking |
| KG handling | Not addressed | Retained for typed relations |
| Backup | Not specified | Git daily auto-commit |
| raw/ protection | chmod -R a-w | Same (chmod 444) |
