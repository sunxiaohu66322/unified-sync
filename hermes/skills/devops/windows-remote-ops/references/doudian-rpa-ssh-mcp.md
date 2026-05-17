# doudian-rpa MCP Server SSH版 (2026-05-11)

## 根因

WinRM 5985/5986端口不通 → pypsrp连接全部失败 → MCP tools全挂（Exit: -1）。

## 架构

```
Linux MCP Client (stdio)
  ↓ JSON-RPC
server_ssh.py (Linux)  ← 当前主力
  ↓ subprocess.run(['ssh', ...])
PowerShell命令 (3号Windows)
  ↓
cookie_keeper.py / playwright 等
```

## server_ssh.py 关键实现

```python
WIN_HOST = "192.168.0.107"
WIN_USER = "Administrator"
WIN_PASS = "Herm3s_W1nRM_2026!"
WIN_BASE = r"C:\Users\Administrator\AppData\Roaming\DouDianBrowsers"

def ssh_exec(ps_cmd, timeout=60):
    cmd = ['ssh', '-o', 'StrictHostKeyChecking=no',
           '-o', f'ConnectTimeout={timeout}',
           WIN_USER + '@' + WIN_HOST, ps_cmd]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 10)
    return {"exit_code": result.returncode, "stdout": result.stdout[:3000], "stderr": result.stderr[:500]}
```

**必须用单行命令，不能用heredoc**：
```python
# ✅
ssh ... 'C:\Python311\python.exe -X utf8 "C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\cookie_keeper.py" status'

# ❌ SSH heredoc在Windows SSH服务器上不兼容
ssh ... 'powershell -File - << 'PSEOF'
命令
PSEOF'
```

## 验证命令

```bash
# 测试status
echo '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"doudian_cookie_keepalive","arguments":{"action":"status"}}}' \
  | timeout 30 python3 /home/simon/.hermes/mcp-servers/doudian-rpa/server_ssh.py

# SSH直接测试
ssh administrator@192.168.0.107 'C:\Python311\python.exe -X utf8 C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\cookie_keeper.py status'
```

## 当前配置

- config.yaml指向: `/home/simon/.hermes/mcp-servers/doudian-rpa/server_ssh.py`
- 7个Tool: record_login, record_action, execute_script, cookie_keepalive, list_recordings, browser_snapshot, trigger_uivision_macro

## 已知问题

1. **browser_snapshot**: 调用Bridge HTTP API（9120端口），Bridge未启动时返回错误
2. **record_login/record_action**: 启动Playwright codegen GUI，SSH无法启动交互式GUI（Session 0问题）

## WinRM恢复后

WinRM修复后应切换回server.py（pypsrp WinRM），SSH subprocess仅作临时降级。
