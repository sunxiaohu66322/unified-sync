# 鲁班双路径未统一问题诊断

**发现日期**：2026-05-13
**会话**：20260513_1840（主人问"鲁班又在拦截啥"）

## 问题现象

主人感觉"鲁班帮倒忙"——守卫拦截了代码操作，但走鲁班又很慢，两头堵死。

## 根因

守卫拦截后的路由指向**老路径**（慢），**新SDK路径**（快）没被用上。

### 两条路径

| | 老路径（守卫指向） | 新SDK路径（未接入） |
|---|---|---|
| 入口 | `hermes_integration.write_code()` | `luban_daemon.route_task_sync()` |
| 核心 | `core.py` → subprocess/电子朝廷 | `luban_daemon.py` → SDK L1 → L2 → L3 |
| 启动 | 慢（subprocess冷启动） | 快（SDK ~1s） |
| 降级 | 无 | 三级降级+熔断器 |
| 日志 | `activity.jsonl` | `luban-system.jsonl` |

### 守卫C3强制模板

`plugins/course-correct/__init__.py` 第265-283行的C3模板返回的代码示例：

```python
# 当前C3模板指向老路径
import sys
sys.path.insert(0, "/home/simon/.hermes/luban")
from hermes_integration import write_code
result = write_code("任务描述", workdir="/项目路径")
```

应该改为：

```python
# 应该指向SDK快速路径
import sys
sys.path.insert(0, "/home/simon/.hermes")
from luban.luban_daemon import route_task_sync
result = route_task_sync(
    prompt="任务描述",
    file_path="/目标文件路径.py",
    session_id="当前会话ID",
    cwd="/项目工作目录",
)
```

## SDK实际性能证据

从 `~/.hermes/luban/logs/activity.jsonl` 最近记录：

| 任务 | 延迟 | 费用 | 路径 |
|------|------|------|------|
| memory_web添加search端点 | 33秒 | $0.36 | SDK |
| task-tree-sync修改 | 51秒 | $0.46 | SDK |
| run_agent.py修改 | 36秒 | $0.34 | SDK |
| health_check.py创建 | 111秒 | $0.76 | SDK |
| doubao_client.py修改 | 95秒 | $0.55 | SDK |
| info_radar.py创建 | 182秒 | $0.35 | SDK |
| doubao_client.py登录提示音 | 95秒 | $0.66 | SDK |

SDK路径工作正常，延迟合理。问题不在SDK。

## 守卫拦截日志证据

从 `~/.hermes/logs/luban-guard.jsonl` 今天（2026-05-13）的记录：

- `write_file /home/simon/doudian_profiles/login_shop.py` → block
- `write_file /home/simon/douyin-chat-analyzer/health_check.py` → block
- `terminal heredoc写.py` → block
- `execute_code open('xxx.py','w')` → block（AST分析）
- `write_file /tmp/test_search_api.py` → block

守卫拦截正常工作，但拦截后的路由指向慢路径。

## 修复方案

1. **更新C3强制模板**：`course-correct/__init__.py` 第265-283行，改为调用 `route_task_sync()`
2. **更新守卫拦截消息**：`course-correct/__init__.py` 第211行，提示文本从"使用execute_code调用luban.write_code()"改为"使用execute_code调用luban.luban_daemon.route_task_sync()"
3. **验证**：修改后重启gateway，触发一次守卫拦截，检查 `luban-system.jsonl` 中route字段是否为 `sdk`

## 历史背景

- 2026-05-12：`luban_daemon.py` 创建，SDK L1路径上线
- 2026-05-12：config.yaml移除luban MCP Server配置，改走execute_code直调
- 2026-05-12：守卫拦截消息从"使用MCP工具luban_write_code"改为"使用execute_code调用luban.write_code()"
- 但这次改的只是消息文本，实际路由仍指向 `hermes_integration.py`（老路径），没有指向 `luban_daemon.py`（新SDK路径）
