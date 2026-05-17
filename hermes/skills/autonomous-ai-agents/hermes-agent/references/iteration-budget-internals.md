# Iteration Budget Internals — IterationBudget Class & Agent Loop

## Overview

The `IterationBudget` class in `run_agent.py` (~line 268) is a thread-safe counter
that limits how many tool-calling iterations an agent can perform in a single
conversation. When the budget is exhausted, the agent is forced to stop and
respond with whatever it has so far.

This is the mechanism behind the "Iteration budget exhausted" / "工具调用预算耗尽"
error message.

## Class Definition (~line 268-310)

```python
class IterationBudget:
    """Thread-safe iteration counter for an agent.

    Each agent (parent or subagent) gets its own IterationBudget.
    The parent's budget is capped at max_iterations (default 90).
    Each subagent gets an independent budget capped at
    delegation.max_iterations (default 50).

    execute_code (programmatic tool calling) iterations are refunded via
    refund() so they don't eat into the budget.
    """

    def __init__(self, max_total: int):
        self.max_total = max_total
        self._used = 0
        self._lock = threading.Lock()

    def consume(self) -> bool:
        """Try to consume one iteration. Returns True if allowed."""
        with self._lock:
            if self._used >= self.max_total:
                return False
            self._used += 1
            return True

    def refund(self) -> None:
        """Give back one iteration (e.g. for execute_code turns)."""
        with self._lock:
            if self._used > 0:
                self._used -= 1

    @property
    def used(self) -> int:
        return self._used

    @property
    def remaining(self) -> int:
        with self._lock:
            return max(0, self.max_total - self._used)
```

## Budget Creation (~line 1002-1004)

```python
# In AIAgent.__init__():
self.iteration_budget = iteration_budget or IterationBudget(max_iterations)
```

- Parent agent: `max_iterations` comes from `agent.max_turns` in config.yaml
- Subagents: `max_iterations` comes from `delegation.max_iterations` in config.yaml
- Subagents can also inherit the parent's budget object (shared budget mode)

## Consumption in the Agent Loop (~line 10590-10610)

```python
# Inside run_conversation() main loop:
api_call_count += 1
self._api_call_count = api_call_count

# Grace call: the budget is exhausted but we gave the model one
# more chance. Consume the grace flag so the loop exits after
# this iteration regardless of outcome.
if self._budget_grace_call:
    self._budget_grace_call = False
elif not self.iteration_budget.consume():
    _turn_exit_reason = "budget_exhausted"
    if not self.quiet_mode:
        self._safe_print(f"\n⚠️  Iteration budget exhausted ({self.iteration_budget.used}/{self.iteration_budget.max_total} iterations used)")
    break
```

## Grace Call Mechanism

When the budget is exhausted, the agent doesn't stop immediately. It gets one
"grace call" — a final LLM invocation with a system message informing the model
that it should wrap up and provide its final answer without calling any more tools.

This is controlled by:
- `_budget_exhausted_injected` (bool): tracks whether the budget-exhausted message
  has been injected into the conversation
- `_budget_grace_call` (bool): allows one more iteration after budget exhaustion

## Refund Mechanism

`execute_code` tool calls are refunded via `self.iteration_budget.refund()` because
they represent programmatic tool calling (the model writes code that calls tools)
rather than direct tool calls from the agent loop. This prevents execute_code
from double-counting iterations.

Other tool calls (terminal, browser, web_search, read_file, etc.) are NOT refunded
and each consume one iteration.

## Config Keys

| Config path | Default | Scope |
|-------------|---------|-------|
| `agent.max_turns` | 90 | Main agent iteration limit |
| `delegation.max_iterations` | 50 | Subagent iteration limit |

## Diagnostic Commands

```bash
# Check current config values
grep -E "max_turns|max_iterations" ~/.hermes/config.yaml

# Find budget exhaustion events in logs
grep -i "budget_exhausted\|iteration budget" ~/.hermes/logs/agent.log | tail -10

# Check budget usage in a specific session (from agent.log)
grep -c "tool_call" ~/.hermes/logs/agent.log  # rough estimate

# View the IterationBudget class definition
sed -n '268,310p' ~/.hermes/hermes-agent/run_agent.py

# View the budget consumption logic in the agent loop
sed -n '10590,10610p' ~/.hermes/hermes-agent/run_agent.py
```

## Common Scenarios That Exhaust Budget

| Scenario | Typical iterations | Why |
|----------|-------------------|-----|
| Simple Q&A | 1-3 | No tool calls needed |
| File read + answer | 2-5 | read_file + maybe search |
| Debugging a bug | 15-40 | Multiple read/grep/terminal cycles |
| Multi-file refactoring | 30-60 | Read + edit + test per file |
| Browser automation | 20-50 | Navigate + interact + verify per page |
| Full project setup | 50-90 | Many sequential tool calls |
| Subagent complex task | 30-50 | Hits 50 limit easily |

## Recommended Config Adjustments

For users who frequently hit budget exhaustion during complex tasks:

```yaml
# ~/.hermes/config.yaml
agent:
  max_turns: 150        # 90 → 150 for complex tasks

delegation:
  max_iterations: 80    # 50 → 80 for subagent tasks
```

For very long autonomous tasks (e.g. overnight runs via gateway/cron):

```yaml
agent:
  max_turns: 200

delegation:
  max_iterations: 100
```

## Relationship to Other Limits

The iteration budget is independent of:
- **Context window limit** — when context fills up, compression triggers (separate mechanism)
- **API rate limits** — 429 errors are handled by retry with backoff
- **Token output limits** — finish_reason='length' triggers continuation loop (separate mechanism)
- **Daily quota** — provider-level daily token limits (separate from iteration budget)

All of these can independently cause the agent to stop or slow down, but only
iteration budget exhaustion produces the "Iteration budget exhausted" message.
