# delegate_task 401根因修复 (2026-05-12)

## 问题
`delegate_task` 子agent报错 `API call failed after 3 retries`，日志显示 `Bearer None` 或模型不匹配。

## 根因链路

1. **delegate_tool.py:1013** — 当 `override_acp_command` 被设置时，强制 `api_mode="chat_completions"`
2. Claude Code subprocess 需要 `api_mode="anthropic_messages"`，不匹配导致401

## 修复

**文件**: `/home/simon/.hermes/hermes-agent/tools/delegate_tool.py`
**行号**: 1013

```python
# 修复前
effective_api_mode = "chat_completions"

# 修复后
effective_api_mode = "anthropic_messages"
```

## 同时修复：守卫拦截消息

**文件**: `/home/simon/.hermes/hermes-agent/plugins/course-correct/__init__.py`
**行号**: 211

```python
# 修复前
f"请使用 MCP 工具 luban_write_code(task=\\"任务描述\\", workdir=\\"\\/项目路径\\") 来修改代码文件。\\n"

# 修复后
f"请使用 execute_code 工具调用 luban.write_code(task=\\"任务描述\\", workdir=\\"\\/项目路径\\") 来修改代码文件。\\n"
```

## 验证结果

```bash
# execute_code → luban.write_code() 链路测试
$ python3 -c "
import sys; sys.path.insert(0, '/home/simon/.hermes/luban')
from core import luban
result = luban.write_code('在/home/simon/test_luban.txt写入鲁班测试成功', workdir='/home/simon')
print(f'Success: {result[\"success\"]}, Latency: {result[\"latency\"]:.1f}s')
"
Success: True, Latency: 25.5s

# 文件内容验证
$ cat /home/simon/test_luban.txt
鲁班测试成功
```

## MCP Server状态

- 端口18792可连接
- `curl http://localhost:18792/health` → "Not Found"（无此endpoint）
- `echo '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' | python3 mcp_server.py` → `{"tools": 0}`（tools/list返回空）
- **结论**: MCP Server运行中但工具发现不工作，改走直接import

## 修改文件清单

| 文件 | 修改 |
|------|------|
| `tools/delegate_tool.py:1013` | `api_mode="chat_completions"` → `"anthropic_messages"` |
| `plugins/course-correct/__init__.py:211` | 守卫消息从MCP改为execute_code+luban.write_code() |
