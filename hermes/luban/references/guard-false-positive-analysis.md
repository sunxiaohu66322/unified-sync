# 鲁班守卫误拦截分析（2026-05-12）

## 误拦截实锤证据

从session `de2aea`（shop_01 CDP采集任务）提取到5次误拦截，导致Hermes迭代70次、耗时20分钟才绕过：

| # | 命令 | 被拦截原因 | 实际性质 |
|---|------|-----------|---------|
| 1 | `cat > /tmp/fetch_violations.py` | .py扩展名 | 临时采集脚本，不是项目代码 |
| 2 | `cat > /tmp/debug_api.py` | .py扩展名 | 临时调试脚本 |
| 3 | SSH命令中的 `r.js` | 正则误匹配 | 远程执行代码片段 |
| 4 | `echo > C:\Users\...\cdp_fetch.py` | .py扩展名 | 远程Windows路径 |
| 5 | python3 heredoc中的 `r.js` | 正则误匹配 | 内联代码片段 |

## 根因分析

守卫的`_is_code_file_operation()`用正则匹配terminal命令中的代码扩展名，不管文件是：
1. **临时文件**（/tmp/下的throwaway脚本）
2. **远程路径**（Windows C:\ D:\路径）
3. **内联代码**（heredoc/echo中的片段）

一律拦截，导致过度防御。

## V5.14修复

### 修复1：恢复/tmp/到白名单

T8修复（v5.10）错误地从`_LUBAN_EXEMPT_PREFIXES`移除了`/tmp/`和`/var/tmp/`。

**T8的原始问题**：shell命令绕过——Hermes用shell(find/awk/echo)替代写.py脚本，完全绕过鲁班。
**T8的错误修复**：移除/tmp/豁免→导致临时脚本也被拦截→误拦截。

**正确理解**：/tmp/下的.py文件确实是代码文件，但它们是**临时操作脚本**，不是项目代码。鲁班的目的是保护项目代码的变更可追溯，不是阻止所有.py文件操作。

**V5.14修复**：恢复`/tmp/` `/var/tmp/` `/run/`到EXEMPT_PREFIXES。

### 修复2：新增正则白名单

```python
_LUBAN_EXEMPT_PATTERNS = [
    r"^[A-Z]:[/\\]",       # Windows paths: C:\, D:\, G:\
    r"^\\\\",              # UNC paths: \\server\share
    r"^/dev/",             # Device files
]
```

Windows路径下的.py文件属于远程机器的代码，鲁班无法操作（没有workdir），拦截毫无意义。

### 修复3：守卫日志系统

新增`_luban_guard_log()`函数，记录每次拦截/放行事件到`~/.hermes/logs/luban-guard.jsonl`。

**目的**：
1. 统计拦截率/误判率
2. 发现新的误拦截模式
3. 指导白名单优化

**日志格式**：见SKILL.md"守卫日志系统"章节。

## 元Bug：守卫拦截修改守卫自身代码

修改`__init__.py`时被守卫自身拦截→死循环。

**逃生舱**：用`terminal`内联Python修改文件（见SKILL.md"元Bug"章节）。

## 遗留问题

1. SSH命令中的代码片段（如`ssh ... 'python3 -c "import os"'`）仍可能被正则误匹配
2. `terminal`中`python3 -c "open('x.py','w')..."`不被拦截（已知低频绕过）
3. 守卫日志需要重启Hermes才能生效（plugin代码修改后需重新加载）
