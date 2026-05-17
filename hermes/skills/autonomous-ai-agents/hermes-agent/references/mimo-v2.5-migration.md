# MiMo-V2.5 Migration Plan for Hermes Agent

**Date**: 2026-05-13
**Status**: ⚠️ ROLLED BACK 2026-05-13. MiMo-V2.5-Pro primary → xfyun/astron-code-latest (cost: 1/4 monthly quota in <1hr). MiMo-V2.5 retained as vision-only. See `references/mimo-rollback-2026-05-13.md` for details.
**DeepSeek Review**: Adversarial brainstorm (Pro, max effort) — MEDIUM risk, controllable with phased rollout
**Production verification**: 21:33 CST — journalctl confirms `model=mimo-v2.5-pro provider=xiaomi base_url=https://token-plan-cn.xiaomimimo.com/v1` in live Telegram traffic.

## Problem Statement

xfyun/astron-code-latest has a real output cap of ~800-1000 tokens despite accepting large `max_tokens` API parameters. This required extensive provider-specific hacks in Hermes core code:

- `chat_completions.py`: xfyun cap at 8192
- `run_agent.py`: continuation boost with provider-specific limits
- `code_execution_tool.py`: dynamic tool description length by provider
- `file_tools.py`: write_file character limit for xfyun

These are "crutches for a crippled model." MiMo-V2.5-Pro's normal output capacity (>4K tokens) eliminates the need for most of these workarounds.

## MiMo-V2.5 Series API Details

| Model | Use Case | API Mode |
|-------|----------|----------|
| MiMo-V2.5-Pro | Primary reasoning, coding, agent orchestration | OpenAI-compatible |
| MiMo-V2.5 | Full multimodal (vision), agent tasks | OpenAI-compatible |
| MiMo-V2.5-TTS | Text-to-speech with voice cloning | TTS-specific |
| MiMo-V2.5-TTS-VoiceClone | Voice cloning variant | TTS-specific |
| MiMo-V2.5-TTS-VoiceDesign | Voice design variant | TTS-specific |

### Endpoints

- **OpenAI-compatible**: `https://token-plan-cn.xiaomimimo.com/v1`
- **Anthropic-compatible**: `https://token-plan-cn.xiaomimimo.com/anthropic`

### Key Specs

- Context length: 1M tokens (MiMo-V2.5-Pro and MiMo-V2.5)
- MoE architecture: 1.02T total params, 420B active
- Agent-specialized: GDPVal-AA #1 open-source, ClawEval #1 open-source
- Orbit plan: limited free period, may charge later

## Migration Decisions

| Position | Current | Target | Rationale |
|----------|---------|--------|-----------|
| Primary model | xfyun/astron-code-latest | **MiMo-V2.5-Pro** | Solves 800-token truncation; stronger agent capabilities |
| Delegation | xfyun/astron-code-latest | **MiMo-V2.5-Pro** | Same reason; subagents hit truncation harder |
| Auxiliary (vision) | minimax/MiniMax-M2.7-highspeed (text-only) | **MiMo-V2.5** | True multimodal; actually processes images |
| Auxiliary (other) | minimax/MiniMax-M2.7-highspeed | **Keep MiniMax** | Heterogeneous disaster recovery; cheap/fast for lightweight tasks |
| Phoenix routing | xfyun+minimax+deepseek | **mimo+minimax+deepseek** | Follow primary model change |
| model_lock | primary=xfyun | **primary=mimo** | Follow primary model change |
| TTS | edge | **Keep edge** (try MiMo-TTS later) | Low priority; edge is stable+free |
| Embedding | Ollama local | **No change** | Xiaomi has no embedding model |

### Why Keep MiniMax (Critical Insight from DeepSeek Review)

If ALL models switch to one provider (Xiaomi), a single API outage kills the entire system. MiniMax as a second provider ensures compression and session_search survive even if Xiaomi goes down. This is **heterogeneous disaster recovery** — not redundancy for performance, but for survival.

MiniMax retains: compression, session_search, title_generation, skills_hub, web_extract, approval
MiMo-V2.5 takes over: vision (true multimodal)

## Configuration Changes Required

### config.yaml

```yaml
model:
  default: MiMo-V2.5-Pro
  provider: xiaomi
  base_url: https://token-plan-cn.xiaomimimo.com/v1
  api_key: ${XIAOMI_API_KEY}
  context_length: 1000000
  max_tokens: 32768

delegation:
  model: MiMo-V2.5-Pro
  provider: xiaomi
  # Do NOT set base_url or api_key here — let provider branch resolve them

model_lock:
  enabled: true
  locked_models:
    primary:
      model: MiMo-V2.5-Pro
      provider: xiaomi
      role: 推演/编码主模型
    lightweight:
      model: MiniMax-M2.7-highspeed
      provider: minimax
      role: 压缩/辅助/速度优先
    deep:
      model: deepseek-v4-pro
      provider: deepseek
      role: 对译/深度推理

auxiliary:
  vision:
    model: MiMo-V2.5
    provider: xiaomi
    api_key: ${XIAOMI_API_KEY}
    base_url: https://token-plan-cn.xiaomimimo.com/v1
  # All other auxiliary tasks stay on MiniMax
```

### .env

```
XIAOMI_API_KEY=tp-cy50becl4fivnu17hogufr41ta6vsrc57drdfyoiajasni1a
```

### Phoenix config.json

```json
{
  "model": {
    "default": "xiaomi",
    "providers": {
      "xiaomi": {
        "api_key_env": "XIAOMI_API_KEY",
        "base_url": "https://token-plan-cn.xiaomimimo.com/v1",
        "model_name": "MiMo-V2.5-Pro",
        "max_tokens": 32768,
        "role": "primary_reasoning"
      },
      "minimax": { "...": "unchanged" },
      "deepseek": { "...": "unchanged" }
    }
  },
  "routing": {
    "default": "xiaomi",
    "task_type_routing": {
      "code_execution": "xiaomi",
      "analysis": "xiaomi",
      "adversary_review": "deepseek",
      "quick_response": "minimax",
      "summarization": "minimax"
    }
  }
}
```

## Execution Log (2026-05-13)

### What actually happened vs planned

**Phoenix config.json structure was different**: `providers` is a `dict` (keyed by provider name), NOT a list. The xfyun entry (created during patching) redundantly pointed to Xiaomi API — had to remove it, keeping only the `xiaomi` entry.

**xfyun hack cleanup was premature to try**: chat_completions.py xfyun hacks remain in place. Provider branch guard (`if provider == "xfyun"`) means they don't fire for Xiaomi, and keeping them enables instant rollback.

**Gateway restart creates exit 75 → auto-recovery**: Patching Phoenix config then restarting gateway caused the gateway to emit exit 75 (TEMPFAIL) once, then auto-restart. This is expected behavior from the `Restart=on-failure` systemd unit — the gateway self-heals. No manual intervention needed.

**CLI session doesn't auto-switch models after restart**: When gateway restarts, existing CLI sessions keep their in-memory model selection. New Telegram sessions (new session_id) use the updated config. Verified via journalctl — Telegram messages at 21:33 hit the new Xiaomi model.

**Correct verification method**: `journalctl -u hermes-gateway | grep "DIAG-AI"` shows live model selection. `agent.log` shows the OLD CLI session's MiniMax usage (pre-restart session). Always check journalctl for gateway's actual routing decisions.

**Model name format**: Use lowercase `mimo-v2.5-pro` — confirmed working via API smoke test (Status 200, thinking mode active, tool_calls returned correctly).

### Token/Context Parameter Adjustments (UPDATED)

| Parameter | xfyun Value | MiMo Value | Notes |
|-----------|-------------|------------|-------|
| `context_length` | 200000 | 1000000 | MiMo supports 1M; set to full capacity |
| `max_tokens` | 131072 | 32768 | Don't need huge output; 32K is safe upper bound |
| `max_tokens` (chat_completions.py) | 8192 (xfyun cap) | **No cap needed** | xfyun cap was workaround; MiMo outputs normally |
| continuation boost | xfyun: 8192, others: 32768 | **No boost needed** | Continuation was for truncation; MiMo shouldn't truncate |

**Key insight**: The xfyun-specific hacks in `chat_completions.py` and `run_agent.py` should be LEFT IN PLACE (not removed). They are harmless when provider != xfyun, and they serve as fallback if we ever need to roll back.

## Phased Rollout Plan

### Phase 0: Smoke Test (1-2 days)
- Configure xiaomi provider in .env and config.yaml
- Run `hermes model` to switch temporarily
- Test: simple query, tool call, code execution, vision
- Verify: no truncation, tool calls parse correctly, response latency acceptable
- Rollback: `hermes config set model.provider xfyun && hermes gateway restart`

### Phase 1: Primary Model Switch (after Phase 0 passes)
- Update model.default, model.provider, model.base_url, model.api_key
- Update delegation.model, delegation.provider
- Update model_lock.locked_models.primary
- Update Phoenix config.json
- Restart gateway
- Monitor: truncation rate (should be 0%), tool call success rate (>99%), latency

### Phase 2: Auxiliary Vision Switch (COMPLETED 2026-05-13 21:49)
- Updated auxiliary.vision to MiMo-V2.5 (xiaomi provider)
- Kept all other auxiliary on MiniMax (compression, approval, session_search, skills_hub, web_extract)
- Smoke test: base64 image input → model responded with visual understanding, finish_reason=stop ✅
- Gateway restarted and stable (PID 270572, 183M memory)

### Phase 3: Optional TTS (low priority, NOT YET DONE)
- Try MiMo-V2.5-TTS, keep edge as fallback

## Top 5 Stability Risks (from DeepSeek Adversarial Review)

1. **MiMo API unavailable → cascade failure**: If primary + auxiliary both on Xiaomi and API goes down, entire system dies. Mitigation: keep MiniMax for non-vision auxiliary tasks; implement circuit breaker.

2. **"OpenAI-compatible" format traps**: tool_calls arguments may have subtle format differences causing parser crashes. Mitigation: 200+ real-scenario tool call regression tests before full switch.

3. **1M context → response time explosion**: Sending 200K+ token context may cause >10s first-token latency, triggering watchdog timeouts. Mitigation: don't blindly use 1M; set practical limits; adaptive timeouts.

4. **Vision hallucination → silent errors**: MiMo-V2.5 multimodal may hallucinate on images, causing approval module to greenlight bad operations. Mitigation: dual-verification for money-critical decisions; log all vision decisions.

5. **Orbit plan expiry → sudden 403**: Free period ends, API returns 403 with no budget prepared. Mitigation: one-click rollback script tested before full switch; cost monitoring with auto-downgrade.

## Rollback Procedure

The xfyun hack code is still in `chat_completions.py` and `run_agent.py` — rollback does NOT require removing these, they simply won't fire since provider != xfyun.

```bash
# Revert config.yaml
hermes config set model.provider xfyun
hermes config set model.default astron-code-latest
hermes config set model.base_url "https://maas-coding-api.cn-huabei-1.xf-yun.com/v2"
hermes config set model.api_key "${XFYUN_API_KEY}"
hermes config set model.context_length 200000
hermes config set model.max_tokens 131072

# Revert delegation
hermes config set delegation.model astron-code-latest
hermes config set delegation.provider xfyun

# Revert model_lock.primary
hermes config set model_lock.locked_models.primary.model astron-code-latest
hermes config set model_lock.locked_models.primary.provider xfyun

# Revert Phoenix config.json
sed -i 's/"xiaomi"/"xfyun"/g' ~/.hermes/phoenix/config.json
sed -i 's/mimo-v2.5-pro/astron-code-latest/g' ~/.hermes/phoenix/config.json
sed -i 's/XIAOMI_API_KEY/XFYUN_API_KEY/g' ~/.hermes/phoenix/config.json
sed -i 's/XIAOMI_BASE_URL/XFYUN_BASE_URL/g' ~/.hermes/phoenix/config.json
sed -i 's/32768/8192/g' ~/.hermes/phoenix/config.json  # xfyun max_tokens

# Restart
sudo hermes gateway restart
```

**⚠️ WARNING**: The `sed` commands below are a THEORETICAL procedure from the pre-deployment review. The ACTUAL rollback (2026-05-13) found that `sed` corrupts `phoenix/config.json` due to Unicode-escaped Chinese characters. Use Python `json.load/dump` instead. Also, the vision model section and model_lock needed separate reverting. For the actual procedure that worked, see `references/mimo-production-log.md` → "Actual Rollback Execution".

**Note**: The xfyun-specific hacks in `chat_completions.py` (8192 cap) and `run_agent.py` (continuation boost) will automatically resume once provider=xfyun is restored.
