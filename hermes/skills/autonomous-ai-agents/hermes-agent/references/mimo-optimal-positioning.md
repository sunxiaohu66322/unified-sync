# MiMo Optimal Positioning Analysis (2026-05-14)

## Context
User purchased Xiaomi MiMo Token Plan Standard (¥99/month, 200M Credits).
As primary model, burned 1/4 quota in <1hr → rolled back to xfyun.
Remaining ~1.5亿 Credits need strategic placement.

## MiMo Credit Pricing (V2 series)
- MiMo-V2-Omni: 1 Token = 1 Credit (cheapest)
- MiMo-V2-Pro: 1 Token = 2 Credits (double cost, stronger reasoning)
- MiMo-V2-Flash: 0.5 Credits/token (lightweight)
- MiMo-V2-TTS: Limited-time free

**⚠️ Model naming**: Token Plan API uses `mimo-v2-pro` and `mimo-v2-omni` as model IDs. Do NOT use `mimo-v2.5-pro` — that's a different, newer model with different pricing.

## MiMo API Configuration
- **Token Plan base_url**: `https://token-plan-cn.xiaomimimo.com/v1` (NOT the pay-as-you-go URL)
- **Pay-as-you-go base_url**: `https://api.xiaomimimo.com/v1`
- **OpenAI-compatible**: Yes, standard `chat.completions.create` format
- **Function Calling**: Supported (confirmed via CSDN tutorials and Java integration guides)
- **Auth**: `Authorization: Bearer $MIMO_API_KEY` or `api-key: $MIMO_API_KEY`
- **Models**: `mimo-v2-pro`, `mimo-v2-flash`, `mimo-v2-omni`

## DeepSeek Two-Round Analysis Summary

### Round 1: Brainstorm (Flash mode)
Evaluated 5 candidate positions:
- **A: vision** → ★★☆☆☆ (user rarely reads images, wasteful)
- **B: compression** → ★★★★☆ (high value but high consumption risk)
- **C: smart_routing cheap** → ★☆☆☆☆ (missile to swat a fly)
- **D: delegate_task** → ★★★★★ (BEST — Agent/Tool Use ≈ Sonnet 4.6)
- **E: mixed multi-slot** → ★★★☆☆ (adds complexity)

### Round 2: Adversarial Review (Pro mode)
Challenged Round 1 assumptions:
1. **Token estimates too optimistic**: Real Agent tasks 15K-30K tokens per call, NOT 5K
2. **API compatibility MUST be tested**: OpenAI format claimed but needs real function calling verification
3. **Fallback required**: MiMo down → must fall back to MiniMax, not naked
4. **Credits "use it all" is wrong mindset**: Unused Credits ≠ waste, forced consumption = waste
5. **Browser Use overestimated**: Omni's Browser Use needs real-world validation
6. **"New agent slot" is impossible**: Hermes has no custom slot architecture, only fixed slots
7. **delegate_task IS configurable**: `delegation.model` and `delegation.provider` in config.yaml are independent from primary model — this was confirmed by reading the actual config

### Core Principle: Forced Consumption = Waste
The user's instinct is "I paid for 1.5亿 Credits, I need to use them all." This is wrong.
- Placing MiMo in a slot where it doesn't add value just to burn Credits = waste
- Placing MiMo where it genuinely improves quality (delegate_task, compression) = value
- If only 75M Credits get used naturally, that's better than forcing 150M through low-value tasks
- **Next month**: If actual usage is ~75M, downgrade to a cheaper plan rather than finding more things to consume

### Final Recommendation: Triple-Slot Positioning

| Slot | Model | Monthly Credits | Rationale |
|------|-------|----------------|-----------|
| **delegate_task** | MiMo-V2-Pro | 40M-60M | Core strength: Agent/Tool Use ≈ Sonnet 4.6 |
| **compression** | MiMo-V2-Omni | 15M-30M | 1M context compression, threshold >100K tokens only |
| **web_extract** | MiMo-V2-Omni | 5M-10M | Long-context web content extraction |
| **Total** | | **60M-100M** | **40-67% of remaining quota** |

Remaining 33-60% as buffer. MiniMax-M2.7-highspeed retained as fallback for all three slots.

**Why NOT higher consumption estimates**: Round 1 estimated 75-120M, but adversarial review showed:
- Real delegate_task frequency is ~20-50/day (not 500), each 15-30K tokens
- Compression only fires when context > threshold, not every turn
- web_extract is occasional, not constant
- Honest estimate: 60-100M is realistic, 1.5亿 is aspirational

## Implementation Checklist
1. Add `xiaomi` provider to `providers` section in config.yaml
2. Add `MIMO_API_KEY` to `.env` (Token Plan key, NOT pay-as-you-go key)
3. Set `delegation.model: mimo-v2-pro` + `delegation.provider: xiaomi`
4. Set `auxiliary.compression.model: mimo-v2-omni` + `auxiliary.compression.provider: xiaomi`
5. Set `auxiliary.web_extract.model: mimo-v2-omni` + `auxiliary.web_extract.provider: xiaomi`
6. Add MiMo to `fallback_providers` list
7. Keep MiniMax-M2.7-highspeed as fallback for compression/web_extract
8. **Compression threshold adjustment**: Must raise threshold so compression only triggers for >100K contexts (Omni is expensive for small compressions)
9. Restart gateway: `hermes gateway run --replace`

## Key Risks
- **Token Plan vs Pay-as-you-go URL mismatch**: Must use `token-plan-cn.xiaomimimo.com` base_url
- **Function calling compatibility untested**: Need real delegate_task test before full deployment
- **Compression threshold must be raised**: Default 0.20 triggers too often with Omni; set to only compress >100K token contexts
- **No streaming stability data**: If streaming fails, need non-streaming fallback path
- **Delegation config pitfall**: Do NOT set `base_url` or `api_key` in delegation section — only `model` + `provider`. The provider branch resolves credentials automatically. Setting `base_url` triggers `provider=custom` hardcoding which breaks auth.

## MiMo-V2-Pro Capability Profile (for slot-matching reference)
- **Agent/Tool Use**: ClawBench 61.5 (2nd tier, after Claude Opus/Sonnet 4.6)
- **Coding Agent**: Same tier as Sonnet 4.6, GPT-5.2
- **Context**: 1M tokens (V2-Omni), standard for V2-Pro
- **Best fit**: Tasks requiring multi-step reasoning + tool calling (exactly what delegate_task does)
- **Worst fit**: Simple single-turn tasks (overkill), vision-only tasks (user rarely uses)
