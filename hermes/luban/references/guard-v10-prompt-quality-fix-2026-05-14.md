# Guard V10 Prompt质量+反问检测修复 (2026-05-14)

## 问题

V9.2降级路由 `_luban_delegate_execute` 生成的prompt只有 `"修改代码文件 {file_path}"`，缺少具体修改指令。
鲁班(Claude Code)收到模糊prompt后反问"请告诉我具体要改什么"→无人回答→任务挂死。

**最近3次鲁班调用全部因此失败**：
- 20:12 doubao_client.py — 反问后无响应
- 20:36 api_server.py — 反问后无响应
- 之前多次类似失败

## 根因

1. **prompt太模糊**：只传了文件路径，没传具体修改内容（old_string/new_string或content）
2. **反问当成功处理**：SDK返回success=True但内容是反问，被当作任务完成
3. **无后续交流**：鲁班反问后没有机制把问题回传给Hermes

## 修复（3个新函数）

### 1. `_build_luban_prompt(tool_name, args, file_path)`

根据tool类型提取完整参数构造精确prompt：

| tool_name | 提取参数 | prompt格式 |
|-----------|---------|-----------|
| write_file | content | "创建/写入文件 {path}，内容如下：\n{content}\n\n直接执行，不要询问" |
| patch | old_string + new_string | "修改文件 {path}：将以下内容：\n{old_string}\n替换为：\n{new_string}\n\n直接执行，不要询问" |
| terminal | command | "在终端执行以下命令：\n{command}\n\n直接执行，不要询问" |
| execute_code | code | "执行以下代码：\n{code}\n\n直接执行，不要询问" |
| 其他 | - | "操作文件 {path}\n\n直接执行，不要询问" |

**关键设计**：末尾加"直接执行，不要询问"防止鲁班反问。

### 2. `_is_luban_asking_back(result_text)`

检测12种反问模式，返回True表示鲁班在反问而非执行：

```python
_ASKING_BACK_PATTERNS = [
    "告诉我", "具体要改什么", "请描述", "没有目标",
    "需要你", "不完整", "不清楚", "没有看到",
    "目标不明确", "详细说明", "更多信息", "什么需求"
]
```

### 3. SDK连接池和delegate路由返回逻辑修改

```python
# SDK连接池返回（约第594行）
if _is_luban_asking_back(result_text):
    # 反问不算成功，继续走下一路由
    pass
else:
    return {"success": True, "result": result_text, "path": "sdk"}

# delegate路由返回（约第627行）
if _is_luban_asking_back(result_text):
    pass
else:
    return {"success": True, "result": result_text, "path": "delegate"}
```

### 4. prompt通过临时文件传递

避免Python字符串拼接时的引号转义问题：
```python
import tempfile
with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
    f.write(prompt)
    prompt_file = f.name
# 传递prompt_file给route_task_sync，而非直接传prompt字符串
```

## 验证

```python
# 测试 _build_luban_prompt
assert "content如下" in _build_luban_prompt("write_file", {"content": "hello"}, "/tmp/test.py")
assert "替换为" in _build_luban_prompt("patch", {"old_string": "a", "new_string": "b"}, "/tmp/test.py")

# 测试 _is_luban_asking_back
assert _is_luban_asking_back("请告诉我具体要改什么") == True
assert _is_luban_asking_back("已成功修改文件") == False
assert _is_luban_asking_back("需要你提供更多信息") == True
```

## 教训

1. **prompt必须包含完整修改指令** — 不能只传文件路径（"修改代码文件 xxx"），必须传old_string+new_string或content
2. **鲁班的反问不能当成功处理** — SDK返回success=True不代表修改完成，鲁班可能只是在反问
3. **反问检测用关键词匹配** — 简单有效，12个反问关键词覆盖常见模式
4. **prompt通过临时文件传递** — 避免Python字符串拼接时的引号转义问题
5. **Hermes↔鲁班沟通断层的通用模式** — 异步调用中，被调用方反问后没有机制回传问题，需要自愈（检测反问→重试/降级）
