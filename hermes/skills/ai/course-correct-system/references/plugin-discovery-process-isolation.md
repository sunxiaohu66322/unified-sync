# Plugin Discovery进程隔离问题（2026-05-11）

## 问题

course-correct守卫代码完全正确，但在Agent子进程中完全不生效。

## 根因

`get_plugin_manager()`是进程内单例。Gateway进程和Agent子进程是不同进程，各有一份独立的PluginManager实例。

- Gateway进程(PID 1394830)启动时调用`discover_plugins()`（gateway/run.py 第2489行），hooks注册成功
- Agent子进程（如CLI会话）启动时**没有调用`discover_plugins()`**，hooks为空
- `get_pre_tool_call_block_message()`遍历空hooks列表，返回None = 不拦截
- `invoke_hook()`的异常被静默吞掉（run_agent.py第9280行 `except Exception: pass`）

## 验证方法

```python
from hermes_cli.plugins import get_plugin_manager
mgr = get_plugin_manager()
print('hooks:', {k: len(v) for k, v in mgr._hooks.items()})
# Agent子进程输出: {}（空）→ 守卫无效
# Gateway进程输出: {'pre_tool_call': 1, ...} → 守卫有效
```

更深入的验证：
```python
from hermes_cli.plugins import get_plugin_manager
mgr = get_plugin_manager()
mgr.discover_and_load(force=True)  # 手动触发discovery
plugin = mgr._plugins.get('course-correct')
print('hooks_registered:', plugin.hooks_registered)
# 应输出: ['pre_tool_call', 'post_tool_call', 'on_session_start', 'on_session_end']

# 直接调用callback测试
callbacks = mgr._hooks.get('pre_tool_call', [])
cb = callbacks[0]
result = cb(tool_name='write_file', args={'path': '/home/simon/.hermes/test.py'}, ...)
print('callback result:', result)  # 应返回 {'action': 'block', 'message': '...'}
```

## 关键发现链

1. 守卫callback逻辑完全正确（手动调用返回正确的block消息）
2. `invoke_hook()`返回空list（hooks未注册）
3. `get_plugin_manager()._hooks`在Agent子进程中为空dict
4. Gateway进程有discovery（gateway/run.py:2489 `self.hooks.discover_and_load()`）
5. Agent子进程没有discovery（run_agent.py中没有调用`discover_plugins()`）

## 修复方向

### 方案1：在run_agent.py添加discover_plugins()调用
- 位置：run_agent.py中Agent类初始化时
- 风险：可能影响启动速度
- 优点：最直接的修复

### 方案2：修改get_pre_tool_call_block_message()为懒discovery
- 首次调用时自动discovery，缓存结果
- 优点：不需要改run_agent.py
- 缺点：首次调用有延迟

### 方案3：在tools_config.py的load_tools中触发discovery
- tools_config.py已有两处`discover_plugins()`调用（第120行和第135行）
- 但这些只在`hermes tools`命令中调用，不在agent运行时调用

## 教训

**不要只改守卫代码就声称修好了**。2026-05-11的教训：
- 改了3次守卫代码（加import、加execute_code、修AST检测）
- 每次都说"修好了"
- 但运行时hooks始终为空，守卫从未生效
- 正确做法：改完代码后，必须在Agent子进程中验证hooks是否注册

## 相关代码路径

- `hermes_cli/plugins.py:1169` — `get_pre_tool_call_block_message()`
- `hermes_cli/plugins.py:1160` — `invoke_hook()`
- `hermes_cli/plugins.py:614` — `PluginManager.discover_and_load()`
- `hermes_cli/gateway.py:2784-2785` — Gateway进程的discovery调用
- `gateway/run.py:2489` — Gateway进程的hooks.discover_and_load()
- `run_agent.py:9276-9281` — Agent子进程的pre_tool_call检查（有try/except pass）
- `hermes_cli/tools_config.py:119-120` — tools命令中的discovery调用
