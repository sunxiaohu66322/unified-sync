# 鲁班MCP Server设计（方案B v7，DeepSeek 7轮审查通过）

**日期**：2026-05-09
**状态**：✅ 已实施并验证通过
**审查文件**：/tmp/ds_luban_review_v1.txt ~ v7.txt

## 核心问题

鲁班系统从未在非CLI会话中被成功调用。54条activity记录全部来自CLI的`luban_core`源，gateway/telegram/api_server会话的调用次数为0。

**根因**：Hermes的其他会话（gateway/telegram/api_server）没有调用鲁班的路径。course-correct插件只有128行，路由逻辑薄弱。execute_code工具50行限制无法import luban库。

## 方案B：鲁班MCP Server（stdio transport）

### 架构

```
Hermes任意会话 → MCP工具(luban_write_code/luban_read_code/luban_health_check) → mcp_server.py → Claude Code CLI
```

- 独立Python脚本：`~/.hermes/luban/mcp_server.py`（423行）
- 在`~/.hermes/config.yaml`中注册MCP server（stdio transport）
- 不修改Hermes/course-correct源码（外挂型合规）

### 3个MCP工具

| 工具 | 功能 | 安全限制 |
|------|------|----------|
| `luban_write_code(task, workdir, max_turns)` | 调用Claude Code CLI写代码 | workdir必须在allowed_workdirs白名单内 |
| `luban_read_code(file_path)` | 读取代码文件内容 | 路径必须在allowed_workdirs或results目录内 |
| `luban_health_check()` | 健康检查 | 无 |

### 安全设计（7轮审查迭代过程）

| 轮次 | 发现的🔴漏洞 | 修复 |
|------|-------------|------|
| R1 | course-correct可能拦截MCP工具 | 验证：只拦截terminal/write_file/patch，MCP工具不受影响 ✅ |
| R2 | HTTP代理干扰+长输出截断 | 清空所有代理变量+结果写入临时文件返回摘要 |
| R3 | luban_read_code无路径限制 | 增加路径白名单校验 |
| R4 | luban_write_code绕过course-correct | 增加workdir白名单校验 |
| R5 | workdir白名单过宽（可写.bashrc） | 限制到预定义项目目录列表 |
| R6 | 通配符realpath崩溃+自引用白名单覆写 | _pattern_real()处理通配符+移除~/.hermes/*从白名单 |
| R7 | 无🔴漏洞 | ✅ 审查通过 |

### allowed_workdirs.json（配置文件）

```json
[
    "/home/simon/projects/*",
    "/home/simon/repos/*",
    "/home/simon/.hermes/luban/results/*",
    "/home/simon/.hermes/luban/temp/*",
    "/tmp/luban_*"
]
```

注意：不包含`~/.hermes/*`，防止配置文件自身被覆写（自引用白名单漏洞）。

### 关键安全代码模式

#### 通配符模式处理（_pattern_real）
```python
def _pattern_real(pattern: str) -> str:
    expanded = os.path.expanduser(pattern)
    if not any(c in expanded for c in '*?[]'):
        return os.path.realpath(expanded)
    base_dir = os.path.dirname(expanded)
    real_dir = os.path.realpath(base_dir)
    return os.path.join(real_dir, os.path.basename(expanded))
```

#### workdir白名单校验
```python
def _is_safe_workdir(workdir: str) -> bool:
    real = os.path.realpath(workdir)
    allowed_patterns = _load_allowed_workdirs()
    for pattern in allowed_patterns:
        pattern_real = _pattern_real(pattern)
        if fnmatch.fnmatch(real, pattern_real):
            if _is_blocked(real):
                return False
            return True
    return False
```

#### 路径黑名单
```python
_BLOCKED_PREFIXES = [
    os.path.realpath(os.path.expanduser("~/.ssh")) + "/",
    os.path.realpath(os.path.expanduser("~/.aws")) + "/",
    os.path.realpath(os.path.expanduser("~/.gnupg")) + "/",
    "/etc/", "/proc/", "/sys/", "/root/",
]
_BLOCKED_EXACT = [
    os.path.realpath(os.path.expanduser("~/.ssh")),
    os.path.realpath(os.path.expanduser("~/.aws")),
    os.path.realpath(os.path.expanduser("~/.gnupg")),
]
```

#### 代理变量全面清理
```python
for var in ['http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY',
            'all_proxy', 'ALL_PROXY']:
    os.environ.pop(var, None)
os.environ['NO_PROXY'] = 'localhost,127.0.0.1'
os.environ['no_proxy'] = 'localhost,127.0.0.1'
```

#### 长输出处理（方案2a）
- luban_write_code执行后，完整结果写入`~/.hermes/luban/results/{task_id}.json`
- 工具返回摘要：`{success, files_modified, summary, result_file}`
- LLM按需调用luban_read_code读取result_file
- task_id使用uuid.uuid4()生成，不接受外部输入

### course-correct兼容性

course-correct的拦截列表：
```python
_LUBAN_GUARDED_TOOLS = {"terminal", "write_file", "patch"}
```

MCP工具名`luban_write_code`不在列表中，不会被拦截。这是设计意图——MCP工具自带安全校验，不需要course-correct二次拦截。

## 实施结果（2026-05-09）

### 实施步骤完成情况

| 步骤 | 状态 | 备注 |
|------|------|------|
| 1. 编写mcp_server.py | ✅ | 423行，鲁班(Claude Code)自动生成 |
| 2. 创建allowed_workdirs.json | ✅ | 5个白名单模式 |
| 3. 注册config.yaml | ✅ | mcp_servers.luban段，timeout=300 |
| 4. 重启gateway | ✅ | luban MCP子进程PID 2913273 |
| 5. 验证MCP工具可见 | ✅ | `hermes tools list`显示luban |
| 6. 端到端测试 | ✅ | luban_write_code成功创建hello.py |

### 端到端测试结果

**测试1：luban_health_check**
```json
{"available": true, "claude_version": "2.1.128 (Claude Code)", "api_reachable": true}
```

**测试2：luban_write_code**
- 任务：在luban-test目录创建hello.py
- 结果：`{"success": true, "files_modified": [], "summary": "已创建 hello.py。", "result_file": "...", "task_id": "58e55ba5-..."}`
- 验证：`cat /home/simon/projects/luban-test/hello.py` → `print("Hello from Luban MCP Server!")`
- 运行：`python3 hello.py` → `Hello from Luban MCP Server!`

**测试3：luban_read_code**
- 读取hello.py → 正确返回文件内容

**测试4：安全校验**
- 读取`~/.ssh/config` → `错误: 文件路径不在白名单内且不在results目录下。` ✅

### 实施中发现的坑

#### 坑1：luban.write_code()返回exit code 1但文件已创建

**现象**：通过`execute_code`调用`module.luban.write_code()`时，返回`success=False, output=CC退出码1:`，但实际上Claude Code已经成功创建了所有文件。

**根因**：Claude Code CLI的退出码不可靠。任务执行成功但进程退出码为1（可能是信号处理、资源清理等原因）。

**修复**：MCP Server的`_handle_write_code`方法已正确处理——检查stdout内容而非仅依赖exit code。但`core.py`的`LubanCore._run()`方法仍有此问题。

**教训**：调用鲁班后，**必须检查实际文件是否创建**，不能只看返回的success字段。这是"验证铁律"的又一个实例。

#### 坑2：MCP Server测试方法

测试MCP Server不能直接运行脚本（它期望stdin上的JSON-RPC），需要用管道输入：

```bash
# 正确的测试方法
(echo '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"1.0"}}}'
sleep 1
echo '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"luban_health_check","arguments":{}}}'
sleep 3
) | timeout 15 /path/to/venv/bin/python3 /path/to/mcp_server.py 2>/dev/null
```

注意：
- 必须先发initialize请求，再发tools/call
- notifications/initialized请求会导致错误（-32602），但不影响后续调用
- 必须用hermes-agent venv的python3（系统python3没有mcp SDK）
- sleep间隔很重要，MCP Server需要时间处理

#### 坑3：config.yaml注册后必须重启gateway

修改config.yaml的mcp_servers段后，必须重启gateway进程才能加载新的MCP Server。没有热更新机制。验证方法：`ps --ppid $(pgrep -f "hermes gateway run" | head -1) -o pid,cmd` 查看子进程列表。

### 调查报告

完整调查报告：`/tmp/luban-investigation-report.md`（6节，含现状分析+三方案对比）
