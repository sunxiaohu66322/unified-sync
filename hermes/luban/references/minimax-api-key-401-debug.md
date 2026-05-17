# MiniMax API Key 401 故障排查

## 症状

delegate_task 子 agent 调用 MiniMax API 返回：
```
401: login fail: Please carry the API secret key in the 'Authorization' field of the request header (1004)
```

## 常见原因

### 1. API key 无效或过期（最常见）
```bash
# 验证 key 是否有效
curl -s -X POST "https://api.minimaxi.com/v1/chat/completions" \
  -H "Authorization: Bearer $MINIMAX_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model": "MiniMax-M2.7-highspeed", "messages": [{"role": "user", "content": "hi"}], "max_tokens": 5}'
```

### 2. key 格式问题：`sk-cp-` 前缀

`sk-cp-` 是 OpenRouter 风格 key，不是 MiniMax 原生 key。

**症状**：curl 测试成功，但 Hermes 子 agent 仍然 401。

**原因**：`.env` 文件中 `source` 后 shell 变量有效，但 Python `os.environ` 中 `MINIMAX_API_KEY` 为空（systemd 服务未加载 `.env`）。实际请求可能用了错误的 key 或空 key。

**验证方法**：
```python
import os
# 在 Hermes 进程环境中检查
print('MINIMAX_API_KEY:', os.environ.get('MINIMAX_API_KEY', 'NOT_SET')[:20])
print('AUXILIARY_APPROVAL_API_KEY:', os.environ.get('AUXILIARY_APPROVAL_API_KEY', 'NOT_SET')[:20])
```

### 3. 需要 `authHeader: true`（参考 GitHub #27600）

某些 MiniMax 部署需要显式设置认证 header。

OpenClaw 的 workaround：
```json
"models": {
  "providers": {
    "minimax-cn": {
      "authHeader": true
    }
  }
}
```

Hermes 中 `_create_openai_client()` 没有为 MiniMax 设置特殊 header。如果确认 key 有效但仍 401，考虑检查 provider 配置是否有 `authHeader` 相关选项。

## 诊断检查表

| 步骤 | 命令/操作 | 预期结果 |
|------|-----------|----------|
| 1. 验证 key 格式 | `echo $MINIMAX_API_KEY` | `sk-cp-` 开头（125字符） |
| 2. curl 测试 | 见上面的 curl 命令 | `SUCCESS` 或 JSON 响应 |
| 3. 检查 Python env | `python3 -c "import os; print(os.environ.get('MINIMAX_API_KEY','NOT_SET')[:20])"` | 有效 key 前缀 |
| 4. 检查 systemd 服务 | `systemctl --user show hermes` | 含正确的 Environment 变量 |

## `.env` vs systemd 环境

`source ~/.hermes/.env` 在 shell 中有效，但 **systemd 服务不加载 `.env`**。如果 Hermes 通过 systemd 启动，环境变量必须在 service 文件的 `Environment=` 中设置，或通过 `EnvironmentFile=` 指向 `.env`。

检查：`cat /proc/$(pgrep hermes)/environ | tr '\0' '\n' | grep MINIMAX`
