# 鲁班硬路由拦截 — course-correct插件实现

## 概述

通过 `plugins/course-correct/__init__.py` 的 `pre_tool_call` hook 实现代码文件操作硬拦截。
当检测到 `write_file`/`patch`/`terminal` 操作代码文件时，直接返回 `{"action": "block"}` 阻止执行。

## 拦截规则

### 拦截的工具
- `write_file`
- `patch`  
- `terminal`（仅限显式文件写入模式）

### 拦截的扩展名（代码文件）
```python
_LUBAN_CODE_EXTENSIONS = frozenset({
    ".py", ".js", ".ts", ".tsx", ".jsx", ".sh", ".bash", ".zsh",
    ".go", ".rs", ".java", ".kt", ".c", ".cpp", ".h", ".hpp",
    ".rb", ".php", ".swift", ".dart", ".lua", ".r", ".R",
    ".sql", ".pl", ".pm", ".m", ".mm", ".scala", ".clj",
})
```

### 例外（不拦截）
```python
_LUBAN_EXEMPT_EXTENSIONS = frozenset({
    ".yaml", ".yml", ".json", ".toml", ".ini", ".env", ".cfg",
    ".md", ".txt", ".csv", ".tsv", ".log", ".service", ".conf",
})

_LUBAN_EXEMPT_PATHS = {"/etc/", "/proc/", "/sys/", "/tmp/", "/var/tmp/"}
```

### terminal拦截模式（仅限显式重定向到代码文件）
```python
patterns = [
    r"[>]\s*(\S+\.(?:py|js|ts|sh|go|rs|java|rb|php))",   # > file.py
    r"tee\s+(\S+\.(?:py|js|ts|sh|go|rs|java|rb|php))",  # tee file.py
    r"cat\s*>\s*(\S+\.(?:py|js|ts|sh|go|rs|java|rb|php))",  # cat > file.py
]
```
**不拦截**：`pip install`、`python3 script.py`、git命令等间接操作。

## 测试用例（12个全通过）

| 工具 | 参数 | 期望结果 |
|------|------|----------|
| write_file | path=/home/simon/test.py | BLOCK |
| write_file | path=/home/simon/config.yaml | allow |
| write_file | path=/tmp/test.py | allow（tmp例外）|
| write_file | path=/home/simon/README.md | allow（md例外）|
| terminal | command="cat > /home/simon/app.py" | BLOCK |
| terminal | command="pip install flask" | allow |
| patch | path=/home/simon/server.js | BLOCK |
| patch | path=/etc/nginx/nginx.conf | allow（系统路径）|
| write_file | path=/home/simon/data.json | allow（json例外）|
| write_file | path=/home/simon/app.tsx | BLOCK |
| write_file | path=/home/simon/deploy.sh | BLOCK |
| terminal | command="python3 -c 'x=1'" | allow |

## 错误消息

被拦截时返回：
```json
{
  "action": "block",
  "message": "⛔ 鲁班路由拦截：代码文件 /path/to/file.py 必须通过鲁班执行！\n请使用 luban.write_code() 或 luban skill 来修改代码文件。\n例外：配置文件(.yaml/.json/.toml)和文本文件(.md/.txt)可直接编辑。"
}
```

## 实现文件

- `~/.hermes/hermes-agent/plugins/course-correct/__init__.py`
  - `_LUBAN_CODE_EXTENSIONS` 常量
  - `_LUBAN_EXEMPT_EXTENSIONS` 常量
  - `_LUBAN_EXEMPT_PATHS` 常量
  - `_LUBAN_GUARDED_TOOLS` 常量
  - `_is_code_file_operation()` 函数
  - `_on_pre_tool_call()` 中调用拦截逻辑

## 调试

```bash
# 检查插件是否加载成功
grep "Failed to load.*course-correct" ~/.hermes/logs/agent.log

# 语法检查
python3 -m py_compile ~/.hermes/hermes-agent/plugins/course-correct/__init__.py

# Gateway重启（插件代码修改后需要）
kill $(pgrep -f "gateway run") 
~/.hermes/hermes-agent/venv/bin/python -m hermes_cli.main gateway run --replace
```

## 踩坑记录

### 语法错误：正则表达式嵌套引号

最初尝试用raw string加双引号：
```python
r'[>]\\s*["\\']?(\\S+\\.(?:py|js|ts|sh|go|rs|java|rb|php))'
```
在三重引号字符串内，`\"` 被Python解析为转义引号，导致语法错误。

**修复方案**：分解pattern构建，避免在raw string中使用 `\"`：
```python
for pat in (
    r"[>]" + r"\s*" + r"(\S+\.(?:py|js|ts|sh|go|rs|java|rb|php))",
    r"tee" + r"\s+" + r"(\S+\.(?:py|js|ts|sh|go|rs|java|rb|php))",
    r"cat" + r"\s*" + r">" + r"\s*" + r"(\S+\.(?:py|js|ts|sh|go|rs|java|rb|php))",
):
```

最终实际使用版本：patterns作为普通字符串拼接，不使用 `\"` 匹配引号（测试证明不需要引号匹配也能捕获常见用法）。
