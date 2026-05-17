# Hermes Sessions API & Memory Steward Architecture

## Sessions API

### Authentication
The dashboard at `http://<host>:9119/` is a SPA. API calls require Bearer token auth.
Token is embedded in the HTML: `window.__HERMES_SESSION_TOKEN__`.

```bash
TOKEN="fgOmXwXIQMUcCyZJo-DQg6-o8Hw2m5lJ7-TqQogbN2I"
curl -s -H "Authorization: Bearer $TOKEN" http://127.0.0.1:9119/api/sessions
```

### Key Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /api/sessions?limit=N&offset=N` | List sessions (paginated) |
| `GET /api/sessions/{id}/messages?limit=N&offset=N` | Get messages for a session |

### Session Object Fields
- `id`, `source` (cli/api_server), `model`, `title`, `preview`
- `started_at` (ISO string for api_server, Unix for cli), `last_active` (Unix float)
- `ended_at` (often null), `end_reason` (cli_close/new_session/null)
- `message_count`, `tool_call_count`, `is_active`
- `input_tokens`, `output_tokens`, `billing_provider`

### Message Object Fields
- `id`, `session_id`, `role` (user/assistant/tool), `content`
- `timestamp` (Unix float from `time.time()`)
- `tool_name`, `tool_calls`, `tool_call_id`
- `reasoning`, `reasoning_content`, `reasoning_details`
- `token_count`, `finish_reason`

### Critical: CLI Resume Timestamp Bug
**Problem**: When a CLI session is resumed (`hermes --resume`), all historical messages are loaded at once. The `append_message()` in `hermes_state.py:1147` uses `time.time()`, so ALL resumed messages get the **same timestamp** (the resume moment).

**Impact**: Messages from hours apart all show the same second. This breaks time-based analysis.

**Workaround** (external, no source code change):
- For API Server sessions: timestamps are accurate
- For CLI sessions: use `session.started_at` and `session.last_active` to interpolate:
  `T_i = started_at + (i / N) * (last_active - started_at)`
- Minimum gap enforcement: 5 seconds between adjacent messages

**Source**: `hermes_state.py` line 1147: `time.time()` in the INSERT statement.

### Current Scale (2026-05-07)
- 878 total sessions in the database
- Mix of cli and api_server sources
- Models: glm-5, deepseek-v4-pro, MiniMax-M2.7-highspeed, astron-code-latest

---

## Memory Steward Architecture (3-Round DeepSeek Design)

### Problem Statement
- User runs multiple Hermes windows in parallel (multi-tasking)
- Phoenix's auto_extract only fires per-conversation (no cross-session view)
- Memory is append-only (no update/delete lifecycle)
- Short conversations waste extraction tokens; long conversations get under-extracted
- CLI resume timestamps are unreliable for time-based analysis

### Architecture: Real-time Light感知 + Daily Global Reorganization

```
[878 sessions] → Sessions API → Memory Steward → Phoenix Memory
                                     │
                     ┌───────────────┼───────────────┐
                     │               │               │
               Every 5min        Daily 5:00AM      Manual trigger
               (light感知)       (global整理)       (on-demand)
                     │               │               │
               Skip short convs   Full user scan    Specified session
               Long convs: summary Topic segmentation Deep extraction
               Detect negation    Cross-window dedup Write L1/L2
               Write L0 short     Conflict resolution Update KG
```

### Key Design Decisions (from 3 rounds of DeepSeek review)

1. **Scan ALL user messages, not just first/last** — User's thinking diverges mid-conversation; must capture every user input
2. **User messages as primary reference (80%), assistant as auxiliary (20%)** — Memory stores user's decisions/preferences, not AI's knowledge
3. **Detect passive decisions** — "AI proposes → user says OK" counts as user's final decision (source=passive_decision)
4. **Daily global reorganization at 5:00 AM** — not 2:00 AM
5. **Every memory must have a timestamp** — dual format: unix (for sorting) + human-readable (for LLM understanding)
6. **Tombstone memories are never deleted** — just filtered from daily retrieval; accessible via time-range queries when user asks "what did I do months ago"

### Memory Lifecycle States
```
Active → Superseded (new fact replaces old, old gets tombstone)
Active → Deprecated (project abandoned)
Active → Suspended (7 days without mention, auto-downgrade)
Suspended → Active (user mentions again)
Any → Archived (cold storage, 30+ days deprecated)
```

### Tombstone Design
```json
{
  "content": "使用Redis做缓存",
  "status": "tombstone",
  "tombstone_reason": "用户同意AI提议，改用Memcached",
  "tombstone_time": "2023-11-01 10:00"
}
```

- Daily retrieval: filter `status != "tombstone"` (zero token cost)
- Time-travel queries: detect temporal anchors ("几个月前", "去年") → switch to time-range query including tombstones

### Extraction Prompt Template (Core)
```
# Role
你是一个严谨的用户意图与决策提取引擎。

# Rules
1. 【用户主导原则】：只提取与用户相关的内容。AI回复仅作上下文参考。
2. 【全量扫描原则】：仔细阅读每一句用户输入，不遗漏中间发散话题。
3. 【被动决策捕获】：AI提议→用户同意/OK = 被动决策，source标记passive_decision。
4. 【时间绑定】：提取的记忆必须包含时间信息。

# Output Format (JSON)
[{"content": "...", "source": "active_decision/passive_decision/preference/fact", "timestamp_human": "YYYY-MM-DD HH:MM"}]
```

### Implementation Constraints
- External addon: no modification to Hermes/Phoenix source code
- Memory Steward = independent Python service + SQLite state DB
- Two Hermes cronjobs: 5min realtime scan + daily 5AM global reorganization
- Write to Phoenix via phoenix-full plugin or direct data file manipulation
- Historical data cold start: 50 sessions/day, ~18 days for 878 sessions

### Topic Segmentation Algorithm
- Slide through user messages in time order
- Detect intent shift via embedding cosine similarity < 0.6 or keyword突变
- Each "topic segment" = one extraction unit for LLM
- Package all user messages in segment + corresponding assistant messages
