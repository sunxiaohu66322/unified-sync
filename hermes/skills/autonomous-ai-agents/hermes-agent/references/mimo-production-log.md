# MiMo V2.5 Production Experience Log

## 2026-05-13: MiMo V2.5 Pro as Primary — ROLLED BACK

**Duration**: ~45 minutes
**Result**: ROLLED BACK to xfyun/astron-code-latest

### What Happened
- MiMo V2.5 Pro deployed as primary model at 21:33 CST
- Within <1 hour, burned through ~25% of monthly quota
- Root cause: MoE architecture (1.02T total / 420B active params) + token pricing = expensive per-token. Combined with 1M context window (model accepts much more context per request), costs compound fast.

### Key Lesson: MiMo Is a Specialist, Not Generalist
MiMo V2.5 Pro's strengths (1M context, no output truncation, top agent benchmarks) are real but only matter in specific scenarios. For daily conversational/coding turns, it's overkill and expensive.

**Best uses** (keep as specialist):
- Vision/multimodal analysis (xfyun has no multimodal)
- Long-context tasks (>200K tokens, e.g. full codebase analysis)
- Complex delegation tasks requiring large output

**NOT suitable for**:
- Primary daily-driver model (cost)
- Simple Q&A turns (wasteful)
- Compression/summarization (MiniMax is cheaper)

### Current Model Stack (post-rollback)
| Role | Model | Provider | Rationale |
|------|-------|----------|-----------|
| Primary (daily) | astron-code-latest | xfyun | Cheap, stable, proven |
| Vision | mimo-v2.5 | xiaomi | Only multimodal option |
| Auxiliary/fast | MiniMax-M2.7-highspeed | minimax | Cheapest, fastest |
| Deep reasoning | deepseek-v4-pro | deepseek | Specialist |

### Rollback Steps Executed
```bash
# config.yaml
hermes config set model.provider xfyun
hermes config set model.default astron-code-latest
hermes config set model.base_url "https://maas-coding-api.cn-huabei-1.xf-yun.com/v2"
hermes config set model.api_key '${XFYUN_API_KEY}'
hermes config set model.context_length 200000
hermes config set model.max_tokens 131072

# delegation
hermes config set delegation.model astron-code-latest
hermes config set delegation.provider xfyun

# model_lock
hermes config set model_lock.locked_models.primary.model astron-code-latest
hermes config set model_lock.locked_models.primary.provider xfyun

# Phoenix config.json: change default to "xfyun", add xfyun provider entry, demote xiaomi to auxiliary
# Vision stays on xiaomi/mimo-v2.5 (xfyun has no multimodal)
# Gateway restart required (kill -9 PID if systemd stop hangs >30s)
```

### Gotcha: model_lock Must Be Updated Separately
`model_lock.locked_models.primary` is a separate config path from `model.default`. If you only update `model:` section but forget `model_lock:`, the lock may override your change or cause confusion. Always update both.

### Actual Rollback Execution (2026-05-13 22:48-22:56 CST)

The rollback was more involved than the planned sed-based procedure. Key differences:

**1. Phoenix config.json is not sed-safe**: The JSON file has Unicode-escaped Chinese characters and complex nested structure. `sed` replacements corrupt the JSON. Used Python `json.load/dump` instead:
```python
import json
with open('/home/simon/.hermes/phoenix/config.json', 'r') as f:
    cfg = json.load(f)
# Modify cfg['routing']['default'], cfg['providers'], etc.
with open('/home/simon/.hermes/phoenix/config.json', 'w') as f:
    json.dump(cfg, f, indent=2, ensure_ascii=False)
```

**2. Vision model also needed reverting**: MiMo was set as vision model too (not just primary). Had to revert `auxiliary.vision` section separately:
```bash
hermes config set auxiliary.vision.model MiniMax-M2.7-highspeed
hermes config set auxiliary.vision.provider minimax
hermes config set auxiliary.vision.api_key '${MINIMAX_API_KEY}'
hermes config set auxiliary.vision.base_url 'https://api.minimaxi.com/anthropic'
```

**3. Git-based verification**: Used Hermes's own git repo to compare pre/post config:
```bash
cd ~/.hermes && git show 882cc0412:config.yaml  # pre-MiMo snapshot
```
This was the most reliable way to verify ALL sections matched, not just the ones we changed.

**4. Gateway restart timeout**: `sudo hermes gateway restart` hung for 10s waiting for old process to stop. Had to `kill -9 PID` then restart. systemd `Restart=always` means it auto-recovers anyway.

**5. Phoenix routing matrix is NOT a rollback target**: `phoenix/core/config.py` has hardcoded xiaomi/mimo references in the routing matrix (part of the "四供应商矩阵" design from before MiMo migration). These are NOT MiMo migration artifacts — they should NOT be reverted. Only `phoenix/config.json` needed cleanup.

### xfyun modelId Concept (Critical)

`astron-code-latest` is an **interface ID** (modelId), NOT a specific model name. The user changes the underlying model in the xfyun backend console without touching Hermes config. This means:
- Hermes config always uses `astron-code-latest` regardless of which model is active behind it
- When xfyun model capabilities change (e.g. output token limit), the Hermes config doesn't need updating — but the provider-specific hacks in `chat_completions.py` (8192 cap) may need adjustment
- Do NOT try to track "which specific model is behind astron-code-latest" — it's controlled externally
