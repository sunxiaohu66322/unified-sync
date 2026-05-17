# Iteration Budget 机制详解

## 两套独立预算

| 层级 | 位置 | 作用 | 上限 | 行为 |
|------|------|------|------|------|
| **IterationBudget** | run_agent.py | 硬限制，控制LLM调用轮次 | max_turns=200 | 耗尽后强制停止 |
| **course-correct** | plugins/course-correct | 软限制，只发通知 | DEFAULT_BUDGET=300 | 只通知，不阻止 |

## IterationBudget 工作原理

```
consume() → used++ → remaining--
refund()  → used-- （退回一次）
```

**触发consume的时机**：每轮LLM API调用开始时（`api_call_count++`）

**自动refund的时机**（run_agent.py第13351行）：
```python
_tc_names = {tc.function.name for tc in assistant_message.tool_calls}
_productive = _tc_names - _NEVER_PARALLEL_TOOLS
if _productive and _productive.issubset(_PRODUCTIVE_TOOLS):
    self.iteration_budget.refund()
```
即：**当本轮所有工具都在_PRODUCTIVE_TOOLS中时，该轮refund**。

## _PRODUCTIVE_TOOLS（run_agent.py第316行）

```python
_PRODUCTIVE_TOOLS = frozenset({
    "execute_code",
    "search_files",
    "read_file",
    "web_search",
    "web_extract",
    "mcp_minimax_web_search",
    "mcp_minimax_understand_image",
    "vision_analyze",
    "mcp_win_tools_win_fetch",
    "mcp_win_tools_win_health",
    "mcp_win_tools_win_copy",
    "session_search",
    "skill_view",
    "skills_list",
    "memory",
    "todo",
})
```

**注意**：terminal、write_file、patch、browser_* 等**写操作类工具不在列表中**，每次调用都消耗迭代。

## 旧数据：为什么会耗尽

历史session `session_20260509_031816_66ba70`（132次tool call）：
- 131次 terminal + 1次 mcp_minimax_web_search
- terminal 不在 _PRODUCTIVE_TOOLS 中，所以 131次terminal = 131次迭代消耗
- 旧上限90轮，所以第91轮被强制停止

## 配置变更记录

| 日期 | max_turns | delegation.max_iterations | DEFAULT_BUDGET |
|------|-----------|--------------------------|----------------|
| 修改前 | 90 | 50 | 30 |
| 修改后 | 200 | 120 | 300 |

## 验证命令

```bash
# 查看当前配置
grep -E "max_turns|max_iterations" ~/.hermes/config.yaml

# 查看 PRODUCTIVE_TOOLS 定义行号
grep -n "_PRODUCTIVE_TOOLS" ~/.hermes/hermes-agent/run_agent.py

# 查看 refund 逻辑行号
grep -n "_productive.issubset" ~/.hermes/hermes-agent/run_agent.py

# 语法检查
python3 -m py_compile ~/.hermes/hermes-agent/run_agent.py

# 查看历史会话的工具分布（调试用）
python3 -c "
import json
with open('~/.hermes/course-correct/metrics/session_XXX.jsonl') as f:
    from collections import Counter
    tools = Counter(json.loads(l).get('tool','?') for l in f)
    print(tools.most_common())
"
```
