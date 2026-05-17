# CJK Token Estimation Bug & System Optimization Audit

**Date**: 2026-05-09
**Source**: Analysis of AI超元域 (win4r) blog posts + Hermes code audit

---

## P0: CJK Token Estimation Bug (CRITICAL)

### Problem

`estimate_tokens_rough()` in `agent/model_metadata.py` (line ~1434) uses `len(text)/4` to estimate token count. This is designed for English (4 chars ≈ 1 token) but **underestimates Chinese by 4-8x** because:

- Chinese: 1 character = 1-2 tokens (Claude BPE), but `len(text)/4` treats it as 0.25 tokens
- "你好世界" → `len=4`, estimate=1 token, actual=4-6 tokens
- 400-char Chinese paragraph → estimate=100, actual=400-800

### Chain of Impact

```
estimate_tokens_rough() ← ROOT CAUSE: CJK underestimation 4-8x
        ↓
tokenCountWithEstimation() ← authoritative context size function
        ↓
┌───────────────┬──────────────────┬──────────────────┐
│  autoCompact  │  microCompact    │ shouldAutoCompact │
│  triggers late│  tool cleanup    │  threshold wrong  │
└───────────────┴──────────────────┴──────────────────┘
```

**Real impact on our system**:
- Compression (`threshold: 0.5`) may not trigger until context is 80%+ full for Chinese conversations
- `protect_last_n: 20` may be insufficient when token count is underestimated
- Long Chinese conversations risk 413 errors (context overflow before compression kicks in)
- xfyun/astron-code-latest with 8192 max_tokens cap makes timing even more critical

### Fix

```python
import re

_CJK_PATTERN = re.compile(
    r'[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff'
    r'\u2e80-\u2eff\u31c0-\u31ef\u3000-\u303f'
    r'\u3040-\u309f\u30a0-\u30ff\uac00-\ud7af]'
)

def estimate_tokens_rough(text: str) -> int:
    """Rough token estimate with CJK awareness.
    CJK: ~1.5 chars/token, Non-CJK: ~4 chars/token
    """
    if not text:
        return 0
    cjk_count = len(_CJK_PATTERN.findall(text))
    non_cjk_len = len(text) - cjk_count
    return int((cjk_count + 1) / 1.5 + (non_cjk_len + 3) / 4)
```

**Safety**: Add `HERMES_TOKEN_ESTIMATE_CJK=true` env var as feature flag. Default off, enable after testing.

### Also Affects Claude Code

Claude Code has the same bug in `src/services/tokenEstimation.ts` line 203-208:
```typescript
export function roughTokenCountEstimation(content: string, bytesPerToken: number = 4): number {
  return Math.round(content.length / bytesPerToken)
}
```
No CJK adjustment. Same 4-8x underestimation. Same cascade (autoCompact, microCompact, shouldAutoCompact all fail).

---

## P1: Wiki Knowledge Base Activation

### Current State
- `~/wiki/` directory structure exists (SCHEMA.md, index.md, raw/, entities/, concepts/)
- `raw/articles/` and `raw/papers/` are **empty** — Ingest has never been executed
- Only ~5 hand-written wiki pages
- No Wiki Steward cron running
- `_pending.md` mechanism not active
- **Wiki is "dead"** — architecture exists but no operational flow

### What's Needed
1. Create wiki-ingest skill (or activate existing llm-wiki skill's ingest flow)
2. Set up Wiki Steward cron (daily scan of L1 diffs → write _pending.md)
3. First batch ingest: CLAUDE.md rules, doudian operation knowledge, Hermes config history
4. Verify Ingest→Answer→Maintain loop works

### Reference
See `llm-wiki` skill for full architecture. The Phoenix fusion (semi-automatic _pending.md) is already designed but never activated.

---

## P2: Luban (Claude Code) Stop Hook — Zero Polling

### Current State
- Claude Code hooks: only PreToolUse (Edit|Write → model-lock-guard, Bash → rtk + luban-guard)
- No Stop or SessionEnd hooks
- When Hermes delegates to Luban, it polls to check completion → wastes tokens

### Fix
Add Stop hook to `~/.claude/settings.json`:
```json
{
  "hooks": {
    "Stop": [{
      "hooks": [{
        "type": "command",
        "command": "bash /home/simon/.hermes/hooks/luban-stop-hook.sh"
      }]
    }]
  }
}
```

Hook script writes `latest.json` with session_id + timestamp + status, then notifies Hermes Gateway API.

---

## P3: Luban Circuit Breaker

### Current State
- Luban tasks can loop forever with no exit mechanism
- No max execution time, no max retry count, no duplicate output detection

### Fix
Add to Luban MCP server:
- Max execution time (default 300s)
- Max retry count (default 3)
- Duplicate output detection (3 consecutive identical outputs = dead loop)
- On trigger: return error + stop, don't continue

---

## P4: Task Template Standardization

### Borrowed From
Codex /goal five-segment template (Objective/Scope/Constraints/Done when/Stop if)

### Application
Create task-template skill. When Luban dispatches tasks, auto-wrap in this structure:
- **Objective**: one-sentence goal (no vague words like "improve/optimize/all")
- **Scope**: boundary — what to change and what NOT to change
- **Constraints**: technical, time, resource constraints (machine-verifiable)
- **Done when**: specific deliverables with file paths or test commands
- **Stop if**: auto-stop conditions to prevent dead loops

---

## P5: Compression Strategy Tuning (Post-P0)

After P0 CJK fix lands:
1. Monitor compression trigger frequency for Chinese conversations
2. If still triggering late: lower `threshold` from 0.5 to 0.4
3. Consider increasing `protect_last_n` from 20 to 25
4. Compression summary template: add Chinese structural sections (current 9 English-only sections)

---

## Items Rejected (Not Applicable)

| Item | Reason |
|------|--------|
| GitNexus | Code base too small (<1K files), ROI low |
| Graphify full deploy | Wiki content too sparse (5 pages), activate first |
| lossless-claw-enhanced | OpenClaw plugin, incompatible with Hermes |
| Gemini 2.5 Flash for auxiliary | MiniMax cost already low, new provider = complexity |
| notebooklm-py | Research tool, irrelevant to e-commerce ops |
| Codex /goal (native) | Platform-specific, cannot port |
| WeChat integration | User explicitly doesn't need |
| Open WebUI | Already have CLI + WebUI solution |

---

## Source Attribution

Analysis based on blog posts by AI超元域 (秦超/Chao Qin, GitHub: win4r):
- https://www.aivi.fyi/llms/ClaudeCode-SourceCode (CJK token estimation)
- https://www.aivi.fyi/llms/hermes-agent-advanced (主副模型省Token)
- https://www.aivi.fyi/llms/hermes-wiki (LLM Wiki + WeChat)
- https://www.aivi.fyi/llms/gitnexus (GitNexus code knowledge graph)
- https://www.aivi.fyi/llms/graphify (Graphify cross-modal knowledge graph)
- https://www.aivi.fyi/aiagents/LossLess-Claw-Enhanced (CJK context engine)
- https://www.aivi.fyi/aiagents/OpenClaw-Agent-Teams (zero-polling hooks)
- https://www.aivi.fyi/llms/introduce-ralph-for-claude-code (Ralph circuit breaker)
- https://www.aivi.fyi/llms/codex-goal (/goal five-segment template)
- https://www.aivi.fyi/llms/notebooklm-py (NotebookLM Python wrapper)
