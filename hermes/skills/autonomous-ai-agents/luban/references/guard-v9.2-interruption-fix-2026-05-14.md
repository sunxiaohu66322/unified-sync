# Guard V9.2 中断修复诊断 — 2026-05-14

## 症状

Session `e37a6d` 在执行 `patch ~/douyin-chat-analyzer/chat_analyzer.py` 成功后，没有后续assistant回复，session中断。主人问"鲁班是不是卡住了"。

## 诊断过程

### 1. Session分析

- 89条消息，39次API调用，39个tool执行
- 最后1条tool返回patch成功，后续无assistant回复
- 不是context满（消息数<100），不是API超时

### 2. Guard日志发现

`~/.hermes/logs/luban-guard.jsonl` 中发现两处block记录：
- 07:16 `block write_file /tmp/download_and_stt.py` — hard拦截
- 07:18 `block patch ~/douyin-chat-analyzer/chat_analyzer.py` — hard拦截

**问题**：`/tmp/` 在V7分级规则中应该是pass级别，`~/douyin-chat-analyzer/` 应该是hard级别。但 `/tmp/` 也被hard拦截了。

### 3. 根因定位

#### Bug 1: 路径normalize缺失

`_determine_guard_level` 函数（`__init__.py` 第608行附近）：

```python
# 修复前 — file_path直接用于prefix匹配
for prefix, level in _GUARD_LEVEL_RULES:
    if file_path.startswith(prefix):  # ~/xxx 无法匹配 /home/simon/xxx
        return level

# 修复后 — 先expanduser再匹配
_normalized = os.path.expanduser(file_path) if file_path.startswith('~/') else file_path
for prefix, level in _GUARD_LEVEL_RULES:
    if _normalized.startswith(prefix):
        return level
```

**影响**：所有 `~/` 开头的路径都无法匹配V7分级规则（因为规则中的prefix是expanduser后的绝对路径如 `/home/simon/doubao/`），全部走default hard拦截。

#### Bug 2: 无fallback导致session卡死

`_handle_code_file_write` 函数（第460-500行附近）：

当SDK连接池 + daemon都不可用时，guard返回block消息（C3模板），期望模型"复制到execute_code执行"。但模型收到error response后不知道如何继续，session直接中断。

```python
# 修复前 — 只有terminal模板回退
if not pool_result:
    # 返回C3模板让模型自己执行 → 模型卡死
    return json.dumps({"error": block_message})

# 修复后 — 自动降级到route_task_sync
if not pool_result:
    delegate_result = _luban_delegate_execute(file_path, code_content, session_id)
    if delegate_result:
        return None  # 放行，代码已通过鲁班执行
    return json.dumps({"error": block_message})  # 最终兜底
```

新增 `_luban_delegate_execute` 函数：
```python
def _luban_delegate_execute(file_path, code_content, session_id):
    """降级路由：通过route_task_sync执行代码修改"""
    import subprocess
    prompt = f"修改文件 {file_path}：{code_content[:500]}"
    try:
        result = subprocess.run(
            ['python3', '-c', 
             f'import sys; sys.path.insert(0,"/home/simon/.hermes"); '
             f'from luban.luban_daemon import route_task_sync; '
             f'print(route_task_sync(prompt="""{prompt}""", file_path="{file_path}", session_id="{session_id}"))'],
            capture_output=True, text=True, timeout=300
        )
        return result.returncode == 0
    except Exception:
        return False
```

### 4. Checkpoint git仓库损坏

43个checkpoint目录中8个缺少 `refs/` 目录结构，导致 `git add -A` 报 `fatal: not a git repository`。

修复脚本：
```bash
for dir in ~/.hermes/checkpoints/*/; do
    if [ ! -d "$dir/refs/heads" ]; then
        mkdir -p "$dir/refs/heads" "$dir/refs/tags" "$dir/objects"
    fi
done
```

## 验证结果

| 路径 | 预期级别 | 修复前 | 修复后 |
|------|---------|--------|--------|
| `~/douyin-chat-analyzer/chat_analyzer.py` | hard | hard(误打误撞) | hard ✅ |
| `/tmp/download_and_stt.py` | pass | hard ❌ | pass ✅ |
| `~/.hermes/luban/test.py` | soft | hard ❌ | soft ✅ |
| `~/projects/test.py` | hard | hard(误打误撞) | hard ✅ |

## 教训

1. **路径normalize是guard的基础前提** — 所有路径比较前必须先expanduser，否则 `~/` 路径永远无法匹配绝对路径prefix
2. **guard拦截后必须有可执行的fallback** — 不能假设模型能正确处理block消息，必须提供自动降级路径
3. **checkpoint git仓库损坏是级联风险** — refs目录缺失导致git操作失败，可能影响状态保存和回滚
4. **诊断时先查guard日志** — `luban-guard.jsonl` 是最直接的证据源，比session文件更容易定位问题
5. **⚠️ 降级路由prompt质量是成败关键** — `_luban_delegate_execute`生成的prompt `"修改文件 {file_path}：{code_content[:500]}"` 太模糊，鲁班反问"改什么"→无人回答→任务挂掉。最近3次调用(20:12 doubao_client.py、20:36 api_server.py)全部因此失败。**prompt必须包含完整修改指令**（old_string/new_string或明确描述改什么改成什么），不能只传文件路径+截断代码

## 待修：prompt质量提升

`_luban_delegate_execute` 的prompt构造需要改进：

```python
# ❌ 当前（太模糊，鲁班无法执行）
prompt = f"修改文件 {file_path}：{code_content[:500]}"

# ✅ 应该（包含完整修改指令）
prompt = f"""修改文件 {file_path}：
将以下内容：
{old_string}
替换为：
{new_string}

修改原因：{reason}"""
```

问题：`_luban_delegate_execute` 目前只接收 `file_path` 和 `code_content`，没有 `old_string`/`new_string` 参数。需要从guard拦截上下文中提取完整的修改意图。
