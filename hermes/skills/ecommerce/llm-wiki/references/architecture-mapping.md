# LLM Wiki ↔ Phoenix Architecture Mapping

Session: 2026-05-10
Trigger: User asked to evaluate LLM Wiki three-layer model against existing memory system

## Three-Layer Mapping

| LLM Wiki Layer | Our Equivalent | Status |
|---|---|---|
| Source/Immutable (raw/) | `~/wiki/llm-wiki/raw/` chmod 555 | ✅ Already implemented |
| Agent-Owned (Wiki pages) | `~/wiki/llm-wiki/{entities,concepts,comparisons,queries}/` | ✅ Already implemented |
| Evolution (conversation → persistent) | Wiki Steward cron (08:00) scans L1 → _pending.md → ingest on trigger | ✅ Already implemented |

## Key Design Decisions

1. **Dual-write, not split-write**: User says "记住" once → both Wiki and Phoenix L1 get updated. Previous design required user to choose which store — this was rejected as unnecessary friction.

2. **Content routing is automatic**: Behavioral rules → L0+Wiki, real-time facts → L1+Wiki, research → Wiki+L1. User never specifies destination.

3. **Wiki is compiled frontend, not fact source**: L1 remains authoritative for real-time facts. Wiki provides structure, cross-references, and navigability that flat L1 facts lack.

4. **Semi-auto flywheel**: Wiki Steward generates _pending.md suggestions daily, but actual page creation requires user trigger ("记住" or "加到wiki"). Fully-auto was rejected because unsupervised page creation causes quality drift.

## L0 Capacity Constraint

MEMORY.md is capped at ~2300 chars. When dual-writing behavioral rules:
- Check remaining capacity first
- If near full, compress existing entries or migrate to L1/Wiki
- Never silently drop a user's "记住" — if L0 can't fit, ensure Wiki still captures it

## Stats at Time of Mapping

- Wiki pages: 12 (entities: 6, concepts: 6)
- Wikilinks: 47, zero dead links
- L1 facts: 1473
- L2 entries: 4 buckets
- Cron jobs: wiki-steward-daily (08:00), wiki-git-autosave (23:00)
