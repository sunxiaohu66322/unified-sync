# delegate_task 子agent 401认证失败 — 调试历史

## 状态：🔴 未解决（截至2026-05-09）

## 症状

调用 `delegate_task()` 时子agent报401错误：
```
"login fail: Please carry the API secret key in the 'Authorization' field"
```

通过请求dump追踪到的根因：
```
request.url: https://api.minimaxi.com/anthropic/chat/completions  ← 错误路径
header Authorization: Bearer None                                   ← API key丢失
```

两个致命问题：
1. **URL路径错误**：用了 `/chat/completions` 而非 `/v1/messages` — 说明走了OpenAI客户端而非Anthropic客户端，`api_mode`在某处被改回了 `chat_completions`
2. **API key为None**：`Bearer None`，子agent根本没拿到MiniMax API key

## 已落地的3处修复

| # | 文件 | 修复内容 | 状态 |
|---|------|---------|------|
| 1 | `phoenix-full/__init__.py` L109-126 | 子agent豁免检测，当子agent的model匹配`delegation.model`时跳过Phoenix路由覆盖 | ✅ 已验证存在 |
| 2 | `run_agent.py` L10501 | `pre_llm_call` hook加 `_delegate_depth > 0` 检测，子agent跳过model override | ✅ 已验证存在 |
| 3 | `config.yaml` L308 | `delegation.api_key` 从 `${MINIMAX_API_KEY}` 改为 `${AUXILIARY_APPROVAL_API_KEY}` | ✅ 已验证存在 |

## Credential解析是正常的

`_resolve_delegation_credentials()` 正确返回：
```
creds[api_mode]: anthropic_messages
creds[provider]: custom
creds[base_url]: https://api.minimaxi.com/anthropic
creds[api_key]: sk-cp-Rt957hV2u...
```

但实际请求用的是 `chat_completions` + `Bearer None`。

## 追踪到的代码链路

1. `delegate_tool.py` → `_build_child_agent()` 构建子agent
2. 子agent的 `effective_model` 取自 `model or parent_agent.model`（L982）
3. 子agent的 `effective_provider` 取自 `override_provider or getattr(parent_agent, "provider", None)`（L984）
4. 父agent的 `provider="xfyun"` 和 `model="astron-code-latest"`
5. Phoenix路由返回 `xfyun/astron-code-latest` 格式 → 400错误
6. `normalize_model_for_provider` 对minimax不应产生xfyun前缀，但某处被覆盖

## 另一个错误模式

```
Error code: 400 - invalid params, unknown model 'xfyun/astron-code-latest' (2013)
```

子agent尝试使用 `xfyun/astron-code-latest` 模型，但xfyun provider不识别 `provider/model` 格式的模型名。

## 最可能的根因（未验证）

`_switch_model` 或 fallback 机制在子agent初始化后重置了 `api_mode` 和 `api_key` 字段。具体位置未定位——追踪到 `run_agent.py` 第1083行 `normalize_model_for_provider` 但该处对minimax不应产生xfyun前缀。

## 关键文件

| 文件 | 作用 |
|------|------|
| `~/.hermes/hermes-agent/run_agent.py` | 主agent循环，AIAgent类，_build_child_agent() |
| `~/.hermes/plugins/phoenix-full/__init__.py` | Phoenix路由，子agent豁免逻辑 |
| `~/.hermes/config.yaml` | delegation配置 |
| `~/.hermes/hermes-agent/gateway/delegate_tool.py` | delegate_task工具定义 |

## 相关会话

| 会话ID | 时间 | 内容 |
|--------|------|------|
| `20260509_012948_9ec00d` | 05-09 01:29 | 验证3处修复，发现model格式不匹配 |
| `20260509_022611_a49ffa` | 05-09 02:26 | 续跑subC2，追踪normalize_model_for_provider |
| `20260509_040136_703981` | 05-09 04:01 | 请求dump发现Bearer None + 错误URL，300+tool calls未定位 |

## 下一步调试方向

1. 在 `_build_child_agent()` 返回前打印子agent的 `api_mode`, `api_key`, `provider`, `model` 四个字段
2. 在 `AIAgent.__init__` 中加日志追踪 `api_mode` 被赋值/覆盖的位置
3. 检查 `_switch_model` 是否在子agent初始化后被调用
4. 检查 `pre_api_request` hook（L10987）是否缺少 `_is_delegate_child` 检查
