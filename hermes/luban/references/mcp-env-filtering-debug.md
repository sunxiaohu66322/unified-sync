# 鲁班MCP Server超时根因：MCP Client环境变量过滤

## 症状

- `luban_health_check()` 返回 `available: true`
- `luban_write_code()` 超时（120秒或300秒）
- 活动日志：`"error": "超时（120秒）"`, `"latency": 0.0`
- Claude Code版本检测正常，但API调用静默失败

## 根因：`tools/mcp_tool.py` 的 `_build_safe_env()` 过滤

**文件**: `hermes-agent/tools/mcp_tool.py` 第252行

```python
_SAFE_ENV_KEYS = frozenset({
    "PATH", "HOME", "USER", "LANG", "LC_ALL", "TERM", "SHELL", "TMPDIR",
})
```

Hermes启动luban MCP server时，**所有API密钥相关环境变量被过滤**：

| 被过滤的变量 | 影响 |
|------------|------|
| `ANTHROPIC_API_KEY` | ❌ 讯飞API Key丢失 |
| `ANTHROPIC_BASE_URL` | ❌ proxy地址丢失 |
| `ANTHROPIC_AUTH_TOKEN` | ❌ 同上 |
| `XFYUN_API_KEY` | ❌ 同上 |
| `API_TIMEOUT_MS` | ❌ 超时配置丢失 |

## 为什么健康检查通过但工具调用超时

- **健康检查**：`health_check()` 用HTTP GET探测xunfei-proxy，**不需要API key** → 返回`available: true`
- **工具调用**：`luban_write_code` → `subprocess.run(claude CLI)` → 调用讯飞API **需要API key** → 被过滤 → **API不可达 → 超时**

## 完整超时链路

```
Hermes主进程
  ↓ MCP Client启动luban
tools/mcp_tool.py _build_safe_env()
  ❌ 过滤掉ANTHROPIC_API_KEY等 → env={PATH, HOME, ...}
  ↓ 启动 mcp_server.py (stdio subprocess)
mcp_server.py
  ✓ os.environ硬编码注入API key（进程内）
  ↓ 启动 Claude Code (subprocess)
subprocess.run(cmd, env=safe_env)  ← env来自_build_safe_env!
  ❌ ANTHROPIC_API_KEY不在env中
  ❌ ANTHROPIC_BASE_URL不在env中
  ↓ Claude Code无法连接讯飞API
  ↓ 超时(120s/300s)
```

## 修复方案：在config.yaml中显式注入API环境变量

```yaml
mcp_servers:
  luban:
    command: /home/simon/.hermes/hermes-agent/venv/bin/python3
    args:
    - /home/simon/.hermes/luban/mcp_server.py
    connect_timeout: 30
    timeout: 300
    env:
      ANTHROPIC_API_KEY: "cfe46d1764d812685df99001b70a2d7a:NDhkY2UxMWI2OGIwNTRiNWQyYWVhMTdl"
      ANTHROPIC_BASE_URL: "http://localhost:18721"
      ANTHROPIC_MODEL: "astron-code-latest"
      API_TIMEOUT_MS: "600000"
      XFYUN_API_KEY: "cfe46d1764d812685df99001b70a2d7a:NDhkY2UxMWI2OGIwNTRiNWQyYWVhMTdl"
      XFYUN_ANTHROPIC_URL: "https://maas-coding-api.cn-huabei-1.xf-yun.com/anthropic"
      XFYUN_OPENAI_URL: "https://maas-coding-api.cn-huabei-1.xf-yun.com/v2"
      XFYUN_MODEL: "astron-code-latest"
```

`_build_safe_env()` 会保留`env:`段配置的变量（第291行 `env.update(user_env)`）。

## 诊断命令

```bash
# 1. 检查最近超时任务的详情
grep '超时' ~/.hermes/luban/logs/activity.jsonl

# 2. 检查MCP server日志中的超时记录
grep '超时\|timeout' ~/.hermes/luban/logs/mcp_server.log

# 3. 模拟SAFE_ENV过滤（验证问题）
python3 -c "
import os
_SAFE_ENV_KEYS = frozenset({'PATH', 'HOME', 'USER', 'LANG', 'LC_ALL', 'TERM', 'SHELL', 'TMPDIR'})
test_env = {'ANTHROPIC_API_KEY': 'test', 'ANTHROPIC_BASE_URL': 'http://localhost:18721'}
safe = {k: v for k, v in test_env.items() if k in _SAFE_ENV_KEYS or k.startswith('XDG_')}
print('保留:', safe)
print('过滤:', set(test_env.keys()) - set(safe.keys()))
"

# 4. 验证config.yaml env配置生效后
# 重启Hermes使MCP server重新连接
# 然后观察luban_write_code是否仍然超时
```

## 附加发现：MCP SDK版本不兼容

`mcp_server.log` 中大量错误：
```
Field required [type=missing, input_value={}, input_type=dict]
Input should be 'notifications/initialized' [type=literal_error]
```

`mcp_server.py` 的请求路由依赖 `method` 字段匹配，但MCP SDK版本升级后字段结构变化。这会导致非预期method的请求被错误路由或丢弃。**暂不影响核心功能**，但需要同步升级`mcp_server.py`以对齐SDK版本。

## 相关文件

- `~/.hermes/hermes-agent/tools/mcp_tool.py` — `_build_safe_env()` 第276行
- `~/.hermes/config.yaml` — luban的env配置段（需添加）
- `~/.hermes/luban/mcp_server.py` — 硬编码API变量（进程内有效）
- `~/.hermes/luban/logs/activity.jsonl` — 超时记录
- `~/.hermes/luban/logs/mcp_server.log` — MCP协议日志
