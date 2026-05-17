# Phoenix Plugin & delegate_task Subagent Bug — Full Diagnostic

## Plugin Architecture

Hermes loads plugins from **two directories**:
- `~/.hermes/plugins/<name>/` — user custom plugins (loaded first)
- `~/.hermes/hermes-agent/plugins/<name>/` — built-in plugins

**Critical**: The plugin name in `config.yaml` determines which is loaded. A hyphenated name (`phoenix-full`) loads from `~/.hermes/plugins/phoenix-full/`, NOT the underscored built-in (`~/.hermes/hermes-agent/plugins/phoenix_full/`). Both may exist on disk but only the one matching config is active.

**How to verify which plugin is active**: Check logs:
```bash
grep "Plugin.*registered hook" ~/.hermes/logs/agent.log | tail -20
```

## Bug History — Three Layers

### Layer 1: Phoenix Model Override (FIXED)

The `phoenix-full` plugin's `pre_llm_call` hook did "进化推荐" routing for ALL agents including subagents, overriding `self.model` with the main agent's model. This caused 400 errors on MiniMax API.

**Fix applied**: Two-part patch:
1. `phoenix-full/__init__.py` — subagent detection via `_del_model in model` (caches delegation.model from config.yaml)
2. `run_agent.py` ~L10501 — `_delegate_depth > 0` check before applying model override

**Status**: ✅ Working. Logs confirm: `[phoenix_full] subagent detected (model=MiniMax-M2.7-highspeed matches delegation config), skipping route override`

### Layer 2: Subagent api_mode + api_key Loss (ROOT CAUSE FOUND — FIX NOT YET APPLIED)

After Layer 1 was fixed, subagents still fail with **401 authentication_error**. Request dump analysis reveals:

```
request.url: https://maas-coding-api.cn-huabei-1.xf-yun.com/v2/chat/completions  ← PARENT'S URL!
header Authorization: Bearer None                                                    ← API KEY IS NONE!
request.body.model: MiniMax-M2.7-highspeed                                          ← correct
```

**ROOT CAUSE (2026-05-09)**: The gateway process loads Python modules from **site-packages** (pip-installed copy), NOT from the source directory `~/.hermes/hermes-agent/`. This means:

- All code edits to `delegate_tool.py` (expandvars fix at L2252) were never loaded
- All code edits to `run_agent.py` (api_mode priority fix, api_key None→empty fix, duplicate api_mode block removal) were never loaded
- The `file_tools.py` IndentationError fix was never loaded
- The `[DIAG-DELEGATE]` diagnostic print was never loaded
- Request dumps continued showing xfyun endpoint + Bearer None after every "fix"

**How to verify which file the gateway loads**:
```python
# In gateway process context:
import tools.delegate_tool
print(tools.delegate_tool.__file__)
# If this shows site-packages path → source edits are invisible
# If this shows ~/.hermes/hermes-agent/tools/ → source edits work
```

**Fix options** (pick one):
1. **`pip install -e .`** in `~/.hermes/hermes-agent/` — makes source dir the live code, changes take effect on restart
2. **Edit site-packages copy** directly — fragile, overwritten on `hermes update`
3. **`PYTHONPATH=~/.hermes/hermes-agent`** before starting gateway — source dir takes priority over site-packages

**Additional bug**: `file_tools.py` line 1044 had an IndentationError (4-space indent on module-level code for `_wf_provider` variable). This caused import failures in the gateway. Fixed by removing the erroneous indentation. But again, the fix was never loaded by the running gateway.

**Code fixes applied to source (all untested because gateway loads site-packages)**:
- `delegate_tool.py` L2252: `os.path.expandvars(configured_api_key)` to expand `${VAR}` in YAML
- `run_agent.py` L1076-1099: api_mode priority — `/anthropic` path check before generic api_mode block
- `run_agent.py`: deleted duplicate api_mode else block (L1101-1115) that overwrote correct api_mode
- `run_agent.py`: 4x `api_key if api_key is not None else ""` to prevent `Bearer None`
- `file_tools.py` L1044-1065: removed 4-space indent from module-level code

### Layer 3: Phoenix Model Override Without Endpoint Sync (LATENT BUG)

When Phoenix routes the **main agent** to a different model (e.g. `minimax/MiniMax-M2.7-highspeed`), `run_agent.py` only updates `self.model` but does NOT update `self.base_url`, `self.provider`, or `self.api_mode`. This causes:

- Model name: `minimax/MiniMax-M2.7-highspeed` (MiniMax)
- Endpoint: `https://chat.xfyun.cn/v2/coding/chat/completions` (still xfyun!)
- Result: 504 timeout (MiniMax model name sent to xfyun endpoint)

**Affects**: Main agent (not subagents, which are now exempt). Visible in logs:
```
Fallback activated: minimax/MiniMax-M2.7-highspeed → astron-code-latest (xfyun)
```

This means Phoenix routed to MiniMax, the request failed at xfyun endpoint, then fallback kicked in.

**Fix needed**: When a plugin hook returns a model override, Hermes core should also resolve and update `base_url`, `provider`, `api_mode`, and `api_key` to match the new model's endpoint. Currently only `self.model` is updated.

### Layer 3b: pre_api_request Hook Model Override (LATENT BUG)

`run_agent.py` line 10987 has a **second** model override path via `pre_api_request` hook results. This path does NOT have the `_delegate_depth` subagent exemption check that was added to `pre_llm_call` (line 10501). Currently Phoenix's `pre_api_request` returns None so it doesn't trigger, but any future plugin that returns a model override via this hook would bypass the subagent protection.

**Fix needed**: Add `_delegate_depth` check at line 10987, mirroring the check at line 10501.

## Hook Call Chain (Current State)

```
delegate_tool._build_child_agent()
  → AIAgent(model=MiniMax-M2.7-highspeed, provider=custom,
            base_url=https://api.minimaxi.com/anthropic,
            api_key=sk-cp-..., api_mode=anthropic_messages)
  → [SOMETHING OVERWRITES api_mode AND api_key HERE]
  → child.run_conversation()
    → invoke_hook("pre_llm_call", model=self.model, ...)
    → phoenix-full._on_pre_llm_call()
      → _is_subagent=True → skips routing ✅
    → invoke_hook("pre_api_request", model=self.model, ...)
    → phoenix-full._on_pre_api_request() → returns None ✅
    → API call with api_mode=chat_completions, api_key=None → 401 ❌
```

## _resolve_delegation_credentials Behavior

When `delegation.base_url` is configured (our case), it takes the **base_url branch** (not the provider branch):

```python
# base_url branch returns:
{
    "model": configured_model,          # "MiniMax-M2.7-highspeed"
    "provider": "custom",               # NOT "minimax" — because base_url path sets custom
    "base_url": configured_base_url,    # "https://api.minimaxi.com/anthropic"
    "api_key": configured_api_key,      # MiniMax key from env
    "api_mode": "anthropic_messages",   # Auto-detected from /anthropic suffix
}
```

When only `delegation.provider` is configured (no base_url), it takes the **provider branch** via `resolve_runtime_provider()`:

```python
# provider branch returns:
{
    "model": configured_model,
    "provider": runtime["provider"],    # e.g. "minimax"
    "base_url": runtime["base_url"],    # e.g. "https://api.minimaxi.com/v1"
    "api_key": runtime["api_key"],
    "api_mode": runtime["api_mode"],    # e.g. "chat_completions"
    "command": runtime.get("command"),
    "args": runtime.get("args"),
}
```

**Key difference**: base_url branch gives `provider=custom` + `api_mode=anthropic_messages`, while provider branch gives `provider=minimax` + `api_mode=chat_completions`. The base_url branch is correct for MiniMax's `/anthropic` endpoint.

## MiniMax Anthropic Endpoint Auth

MiniMax's `/anthropic` endpoint requires **Bearer auth** (`Authorization: Bearer <key>`), not Anthropic's native `x-api-key` header. The `anthropic_adapter.py` handles this:

```python
def _requires_bearer_auth(base_url):
    # Returns True for api.minimaxi.com/anthropic
    normalized = base_url.rstrip("/").lower()
    return normalized.startswith(("https://api.minimax.io/anthropic", "https://api.minimaxi.com/anthropic"))

# In build_anthropic_client():
elif _requires_bearer_auth(normalized_base_url):
    kwargs["auth_token"] = api_key  # Bearer auth, not x-api-key
```

**Verification**: Direct test works:
```bash
# Anthropic SDK with auth_token (Bearer)
python3 -c "
from anthropic import Anthropic
client = Anthropic(auth_token='$AUXILIARY_APPROVAL_API_KEY', base_url='https://api.minimaxi.com/anthropic')
resp = client.messages.create(model='MiniMax-M2.7-highspeed', max_tokens=10, messages=[{'role':'user','content':'hi'}])
print('OK:', resp.stop_reason)
"
```

## Subagent Detection Methods (Ranked by Reliability)

| Method | Available in hook? | Reliability |
|--------|-------------------|-------------|
| `self._delegate_depth > 0` | No (hook kwargs don't include agent) | ★★★★★ (in core code) |
| Model matches delegation config | Yes (via `kwargs["model"]`) | ★★★★ (works if delegation model ≠ main model) |
| `session_id` prefix | Yes | ★★ (subagent session_ids have no special prefix) |
| `ephemeral_system_prompt` | No | ★★★ (not in hook kwargs) |

## delegation Config (Current)

```yaml
delegation:
  model: MiniMax-M2.7-highspeed
  provider: minimax
  base_url: https://api.minimaxi.com/anthropic
  api_key: '${AUXILIARY_APPROVAL_API_KEY}'
  inherit_mcp_toolsets: true
```

**Note**: `base_url` is set, so `_resolve_delegation_credentials` takes the base_url branch (returns `provider=custom`, `api_mode=anthropic_messages`). The `provider: minimax` field is ignored when `base_url` is present.

## Diagnostic Commands

```bash
# Check which phoenix plugin is active
grep "phoenix.*registered hook" ~/.hermes/logs/agent.log | tail -5

# Check delegation config
grep -A8 "^delegation:" ~/.hermes/config.yaml

# Check subagent errors (401 = auth, 400 = model mismatch, 504 = endpoint mismatch)
grep "subagent.*Non-retryable\|subagent.*401\|subagent.*400" ~/.hermes/logs/errors.log | tail -10

# Check phoenix routing decisions
grep "phoenix_full.*route\|model override\|subagent detected" ~/.hermes/logs/agent.log | tail -10

# Check request dumps for subagent failures
ls -lt ~/.hermes/sessions/request_dump_* | head -5

# Analyze a request dump
python3 -c "
import json, sys
with open(sys.argv[1]) as f: d = json.load(f)
req = d.get('request', {})
print('URL:', req.get('url', 'N/A'))
print('Model:', req.get('body', {}).get('model', req.get('json_data', {}).get('model', 'N/A')))
headers = req.get('headers', {})
for h in ['Authorization', 'x-api-key']:
    print(f'{h}: {headers.get(h, \"NOT PRESENT\")}')
"

# Test MiniMax anthropic endpoint directly
source ~/.hermes/hermes-agent/venv/bin/activate
python3 -c "
from anthropic import Anthropic
import os
client = Anthropic(auth_token=os.environ['AUXILIARY_APPROVAL_API_KEY'], base_url='https://api.minimaxi.com/anthropic')
resp = client.messages.create(model='MiniMax-M2.7-highspeed', max_tokens=10, messages=[{'role':'user','content':'hi'}])
print('OK:', resp.stop_reason)
"

# Simulate _resolve_delegation_credentials
source ~/.hermes/hermes-agent/venv/bin/activate
python3 -c "
from tools.delegate_tool import _load_config, _resolve_delegation_credentials
cfg = _load_config()
class P: model='xfyun/astron-code-latest'; provider='custom'; base_url='https://chat.xfyun.cn/v2/coding/chat/completions'; api_mode='chat_completions'; api_key='x'; _client_kwargs={'api_key':'x'}; _delegate_depth=0
creds = _resolve_delegation_credentials(cfg, P())
for k,v in creds.items():
    if 'key' in k.lower() and v: v = v[:12]+'...'
    print(f'{k}: {v}')
"
```

## Files to Patch / Investigate

| File | Change | Status |
|------|--------|--------|
| `~/.hermes/plugins/phoenix-full/__init__.py` | Subagent detection in `_on_pre_llm_call` | ✅ Done |
| `~/.hermes/hermes-agent/run_agent.py` ~L10501 | `_delegate_depth` check in `pre_llm_call` model override | ✅ Done |
| `~/.hermes/hermes-agent/run_agent.py` ~L10987 | `_delegate_depth` check in `pre_api_request` model override | ❌ Not done (latent bug) |
| `~/.hermes/hermes-agent/run_agent.py` | Model override should also update base_url/provider/api_mode | ❌ Not done (latent bug) |
| `~/.hermes/hermes-agent/tools/delegate_tool.py` ~L2252 | `os.path.expandvars()` for `${VAR}` in api_key | ✅ In source, NOT loaded by gateway |
| `~/.hermes/hermes-agent/run_agent.py` L1076-1099 | api_mode priority fix (`/anthropic` check first) | ✅ In source, NOT loaded by gateway |
| `~/.hermes/hermes-agent/run_agent.py` L1101-1115 | Deleted duplicate api_mode else block | ✅ In source, NOT loaded by gateway |
| `~/.hermes/hermes-agent/run_agent.py` | 4x api_key None→empty string | ✅ In source, NOT loaded by gateway |
| `~/.hermes/hermes-agent/tools/file_tools.py` L1044-1065 | Removed 4-space indent (IndentationError) | ✅ In source, NOT loaded by gateway |
| `~/.hermes/hermes-agent/tools/delegate_tool.py` ~L987 | `[DIAG-DELEGATE]` diagnostic print | ✅ In source, NOT loaded by gateway |
| **Gateway module loading** | **`pip install -e .` or PYTHONPATH to load source edits** | ❌ **NOT DONE — blocking all fixes** |

## Backup Convention

Always backup before patching:
```bash
cp FILE FILE.bak.$(date +%Y%m%d%H%M)
```