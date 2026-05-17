# 鲁班守卫 invoke_hook 自动 Discovery 修复

**日期**: 2026-05-11
**关联任务**: T8(守卫绕过漏洞) + T7(MCP调用慢) — 合并处理

## 问题

Agent子进程中 `invoke_hook()` 返回空列表，守卫完全不生效。

### 根因

1. `get_plugin_manager()` 是进程内单例
2. Gateway进程启动时调用 `discover_plugins()`，hooks非空
3. Agent子进程（run_agent.py）从未调用 `discover_plugins()`，hooks为空
4. `invoke_hook()` 直接读 `self._hooks`，不做discovery，返回空列表

### 修复（3行代码）

文件：`hermes_cli/plugins.py` 第1160行，模块级 `invoke_hook()` 函数

```python
def invoke_hook(hook_name: str, **kwargs: Any) -> List[Any]:
    """..."""
    manager = get_plugin_manager()
    if not manager._hooks:          # ← 新增：自动discovery
        manager.discover_and_load() # ← 新增
    return manager.invoke_hook(hook_name, **kwargs)
```

### 验证

6/6 测试用例通过（新进程模拟）：

| 工具 | 目标 | 预期 | 结果 |
|------|------|------|------|
| write_file | test.py | BLOCKED | ✅ |
| patch | test.py | BLOCKED | ✅ |
| execute_code | open("test.py","w") | BLOCKED | ✅ |
| terminal | echo > test.py | BLOCKED | ✅ |
| write_file | test.md | ALLOWED | ✅ |
| write_file | test.json | ALLOWED | ✅ |

## 测试陷阱：/tmp 在 EXEMPT_PREFIXES 中

守卫代码中 `/tmp/` 在 `_LUBAN_EXEMPT_PREFIXES` 白名单里。测试文件放在 `/tmp/` 下会被放行，导致误判守卫不工作。

**正确做法**：用非/tmp路径测试，如 `/home/simon/project/test.py`。

## T7+T8 合并分析

两个任务共享同一代码库，修复互相依赖：

| 维度 | T8守卫绕过 | T7 MCP调用慢 | 合并后 |
|------|-----------|-------------|--------|
| 根因 | execute_code不在守卫列表 | stdin超时+冷启动 | 同一套调用链 |
| 已修复 | execute_code加入守卫+AST检测 | invoke_hook自动discovery | 两处改动互相依赖 |
| 已澄清 | — | warm pool不可行(3s/180s<5%) | T7核心价值=守卫拦截 |

### T7 MCP调用优化结论

- **stdin超时** = SDK误报，不影响功能
- **冷启动3秒** vs 任务执行30-180秒 = 占比<5%，不是瓶颈
- **warm pool不可行**：Claude Code `-p` 模式是"读stdin→执行→输出→退出"，不是交互式shell
- **stream-json模式**：仍是一次性的，执行完进程退出，无法保持等待后续任务

## 完整修改清单

1. `plugins/course-correct/__init__.py:71` — `_LUBAN_GUARDED_TOOLS` 加入 `execute_code`
2. `plugins/course-correct/__init__.py:82-121` — 新增AST分析检测execute_code写代码文件
3. `hermes_cli/plugins.py:1160-1168` — `invoke_hook` 加自动discovery，3行代码
