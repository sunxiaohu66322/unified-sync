# xunfei-proxy 部署配置（v5.2）

讯飞API代理，将请求转发到 `https://maas-coding-api.cn-huabei-1.xf-yun.com/anthropic`，并注入 `x-api-key` header。

## 文件位置

- 脚本：`~/.claude/xunfei-proxy.py`
- systemd服务：`~/.config/systemd/user/xunfei-proxy.service`

## systemd自启动配置（v5.2新增）

```ini
[Unit]
Description=Xunfei API Proxy for Claude Code (Luban)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
ExecStart=/home/simon/.hermes/hermes-agent/venv/bin/python3 /home/simon/.claude/xunfei-proxy.py
Restart=always
RestartSec=5
Environment=XF_API_KEY=cfe46d1764d812685df99001b70a2d7a:NDhkY2UxMWI2OGIwNTRiNWQyYWVhMTdl

[Install]
WantedBy=multi-user.target
```

**部署步骤：**
```bash
mkdir -p ~/.config/systemd/user
# 写入以上内容到 ~/.config/systemd/user/xunfei-proxy.service
systemctl --user daemon-reload
systemctl --user enable xunfei-proxy.service
systemctl --user start xunfei-proxy.service
loginctl enable-linger simon   # 允许用户未登录时服务运行
```

**验证：**
```bash
systemctl --user status xunfei-proxy.service
ss -tlnp | grep 18721
```

## 关键行为

### HTTP 403 on GET / 是正常行为
- proxy对`GET /`返回403是因为讯飞API对无效路径返回"not found"
- 这**不代表代理坏了**，只是上游拒绝了请求
- health_check中捕获`urllib.error.HTTPError`，把HTTP错误视为"代理可达"
- 实际POST请求（Claude Code调用）正常工作

### 与Claude Code的交互流程
```
鲁班 subprocess.run(env={ANTHROPIC_AUTH_TOKEN=..., ANTHROPIC_BASE_URL=http://localhost:18721})
    ↓
Claude Code CLI
    ↓ (HTTP POST with ANTHROPIC_AUTH_TOKEN)
xunfei-proxy (127.0.0.1:18721)
    ↓ (替换 x-api-key header)
讯飞API (https://maas-coding-api.cn-huabei-1.xf-yun.com/anthropic)
```

## API配置

| 参数 | 值 |
|------|-----|
| API Key | `cfe46d1764d812685df99001b70a2d7a:NDhkY2UxMWI2OGIwNTRiNWQyYWVhMTdl` |
| Anthropic URL | `https://maas-coding-api.cn-huabei-1.xf-yun.com/anthropic` |
| OpenAI URL | `https://maas-coding-api.cn-huabei-1.xf-yun.com/v2` |
| 模型 | `astron-code-latest` |
| 代理端口 | `18721`（只绑127.0.0.1，不对外） |

## 故障排查

```bash
# 代理是否在跑
ss -tlnp | grep 18721

# 查看systemd日志
journalctl --user -u xunfei-proxy.service --no-pager -n 20

# 手动测试代理
curl -v http://localhost:18721/

# 测试代理到讯飞连通性（应返回403/404，不是connection refused）
curl -v -X POST http://localhost:18721/anthropic/v1/messages \
  -H "Content-Type: application/json" \
  -H "x-api-key: cfe46d1764d812685df99001b70a2d7a:NDhkY2UxMWI2OGIwNTRiNWQyYWVhMTdl" \
  -H "anthropic-version: 2023-06-01" \
  -d '{"model":"astron-code-latest","messages":[{"role":"user","content":"hi"}],"max_tokens":10}'
```

## 重启后自恢复

`loginctl enable-linger simon` 确保：
- 用户未登录时systemd user manager也能运行
- 机器重启后proxy自动启动
- 即使手动杀进程，systemd 5秒后自动重启
