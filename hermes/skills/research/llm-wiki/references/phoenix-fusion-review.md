# LLM Wiki + Phoenix Fusion: DeepSeek Adversarial Review (3 Rounds)

## V1 Review (Round 1): 3 Critical + 4 High + 4 Medium + 1 Low

### Critical Findings
1. **Dual-Write Consistency Gap**: Memory Steward writes L1 every 5min, but no mechanism syncs to Wiki → two divergent stores
2. **Query Routing Ambiguous**: Hermes doesn't know when to query Wiki vs L1
3. **KG Can't Be Replaced by Plain Wikilinks**: Untyped links lose semantic relation info

### High Findings
4. Maintenance burden (manual index/log/link updates)
5. No backup/versioning for Wiki files
6. Data flywheel fractured (conversation → direct Wiki bypasses L1)
7. Phoenix subsystems (evolution.json, diary.json) orphaned

---

## V2 Review (Round 2): Materialized View Architecture

### Critical Findings (New)
1. **Materialized view delay creates inconsistency window**: Bridge 15min lag → Wiki stale during L1→Wiki window
2. **Non-atomic Bridge rebuild**: Delete+write not atomic, crash mid-operation leaves broken Wiki
3. **Typed wikilink `[[page|relation]]` breaks Obsidian**: Pipe is alias syntax, not relation type

### High Findings (Residual/New)
4. Query routing still ambiguous (concept vs fact boundary fuzzy)
5. Data flywheel can still be bypassed (no enforcement of L1-first pipeline)
6. Maintenance burden transferred, not eliminated (Bridge monitoring, broken link auto-fix)
7. Git backup inadequate for disaster recovery

---

## V3 Review (Round 3): Semi-Automatic Prompt-Driven Compilation

**Architecture change**: Abandoned automatic Bridge entirely. Wiki = trigger-based Skill + daily prompt generation.

### Critical Findings (Residual)
1. **Knowledge split without auto-sync**: Wiki and L1 evolve independently → Wiki becomes stale over months
2. **Flywheel stalls with pure manual ingest**: Users forget to trigger ingest → Wiki dies

### High Findings
3. No Wiki↔L1 reference integrity check (L1 facts deleted, Wiki still references them)
4. Git local-only backup has no disaster recovery
5. Large page split can break internal links during partial ingest updates

### Medium Findings
6. Query routing relies on natural language hints, not enforced routing
7. No mandatory diff analysis during ingest → duplicate or missed updates
8. Dropping typed wikilinks weakens relation discovery

### Positive Assessment (What v3 Got Right)
- ✅ Hermes Skill mode attachment — satisfies owner's "attach to main system" requirement
- ✅ Bridge dual-write Critical problem eliminated — no automatic sync, no consistency nightmare
- ✅ Directory structure and logging standardized (win4r's per-day logs, page splitting)
- ✅ Clear exclusion boundaries (diary/evolution not auto-converted)

---

## Final Architectural Decisions

### 1. Semi-Automatic: Wiki Steward + Trigger-Based Ingest
**Decision**: Daily cron scans L1 diffs → writes `_pending.md` prompts → Hermes asks user → user confirms → ingest
**Rationale**: Pure manual = flywheel stalls (Critical). Pure auto Bridge = dual-write unsolvable (Critical). Semi-auto is the viable middle ground.

### 2. Wiki = Hermes Skill, NOT Independent System
**Decision**: Wiki operates as a Hermes Skill (trigger-based ingest/query/lint/compile)
**Rationale**: Owner's iron rule — "all new things must attach to Hermes or Phoenix, independent projects collapse"

### 3. KG Retained, Never Replaced by Wikilinks
**Decision**: Keep `self_wiring_kg.json`. Wikilinks = navigation only. Typed relations in frontmatter or KG.
**Rationale**: `[[page|relation_type]]` breaks Obsidian (Critical in v2). Untyped links can't express semantics.

### 4. Query Routing: L1 Wins When In Doubt
**Decision**: L1 = real-time facts (authority). Wiki = structured concepts (supplementary). L1 wins on conflict.
**Rationale**: Wiki is always potentially stale. L1 is the single source of truth.

### 5. Directory Structure: win4r's Convention
**Decision**: `~/wiki/llm-wiki/` (not `~/wiki/` directly), `log/YYYYMMDD.md` (per-day), `_archive/`, `_pending.md`
**Rationale**: Aligns with win4r/llm-wiki-claude-skill's Hermes adapter (v3.0.0), proven in community use.

### 6. What NOT to Build (Hard Exclusions)
- ❌ Automatic L1→Wiki Bridge (dual-write Critical, atomic rebuild Critical)
- ❌ Typed wikilink syntax (breaks Obsidian)
- ❌ Auto-convert diary.json/evolution.json to Wiki (data bloat)
- ❌ Wiki as independent data source (violates owner's architecture rule)

---

## Reference: win4r/llm-wiki-claude-skill

Source: https://github.com/win4r/llm-wiki-claude-skill
Author: Chao Qin (win4r), https://www.aivi.fyi/
Hermes Adapter: adapters/hermes/SKILL.md (v3.0.0)

Key features adopted:
- Per-day log files (`log/YYYYMMDD.md`) instead of single `log.md`
- Page splitting at >1200 words into subdirectories
- `raw/refs/` pointer files for large binaries
- Wiki vs Memory boundary: learning → wiki, behavior → memory
- Orientation reads: SCHEMA.md → index.md → recent log days
- `_archive/` for superseded content
- Lint script with 8+ check categories

Key differences from our adaptation:
- win4r's version is purely trigger-based (no Wiki Steward cron)
- Our version adds `_pending.md` semi-automatic prompt mechanism
- Our version has explicit Phoenix L1 integration (query routing, ttl marking)
- Our version preserves KG for typed relations
