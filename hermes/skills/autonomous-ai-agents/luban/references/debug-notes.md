# Luban 调试笔记

## CC执行后session_id为空的原因和修复

**问题**：CC执行成功，但`session_id`字段始终为空。

**根因**：`_extract_session_id()`只在stderr中查找`Session:`字符串，但CC的`-p`模式（print）的JSON输出中，`session_id`在stdout的JSON顶层字段里，不在stderr中。

**正确提取方式**（2026-05-07验证）：
```python
# CC stdout输出的JSON顶层就有session_id
{
  "session_id": "654e51c8-1f78-4ad7-b47b-a0bf92f7fba9",
  "result": "...",
  ...
}
```
从`result.stdout.strip()`解析JSON后取`data.get("session_id", "")`。

## workdir不存在导致CC静默失败的Bug

**问题**：`write_code()`返回`success=False, latency=0`，状态文件一直是`running`。

**根因**：`_validate_workdir()`允许任意目录（V5放开），但`subprocess.run`的`cwd`参数指向不存在的目录时，命令立即失败（退出码2）。

**修复**：在`_run()`中，验证workdir后立即创建：
```python
if safe_workdir:
    os.makedirs(safe_workdir, exist_ok=True)
```

**经验**：CC CLI的行为是——如果cwd不存在，命令不执行，静默失败（返回码0但无输出）。所以即使CC返回成功，latency也是0。

## diff分析在非git目录返回空

**现象**：`diff_summary`为空。

**原因**：`_analyze_git_diff()`依赖`git diff`命令，非git仓库返回空是正常行为，不是bug。

**验证**：在git仓库中执行才能拿到diff摘要。在`/tmp`临时目录（非git）测试时，`files_created`正常，`diff_summary`为空属于预期行为。

## CC的`--output-format json`行为

```
claude -p "..." --output-format json --dangerously-skip-permissions
```
输出格式：
- `result`: 执行结果文本
- `session_id`: 会话ID（用于resume）
- `total_cost_usd`: 费用
- `stop_reason`: 停止原因
- `usage`: token用量

stderr包含进度日志和诊断信息，但session_id主要在stdout的JSON里。
