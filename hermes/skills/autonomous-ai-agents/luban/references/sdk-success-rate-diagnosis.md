# SDK成功率诊断与改进方案（2026-05-13，2026-05-14更新）

## 监控数据（2026-05-14最新）

```
SDK成功率: 88.4% (真实，排除测试桩)
L0 Pool路由: 90% (36/40，最近24小时)
熔断器状态: 全部closed (sdk/subprocess/delegate)
绕过事件: 1次
守卫拦截: 128次block + 160次deadend_alert + 23次soft_warn
降级次数: 8次
```

## 历史数据对比

| 日期 | SDK成功率 | Pool占比 | 备注 |
|------|----------|---------|------|
| 05-13 01:00 | 20% (1/5) | 0% | 小样本+3类根因 |
| 05-14 15:00 | 88.4% | 90% | pool_exhausted已自恢复 |

## ⚠️ 诊断纠正（2026-05-14）

之前诊断"pool_exhausted导致L0连接池被禁用"是**错误的**：
- `pool_exhausted`仅出现1次（05-13 20:17），之后自动恢复
- 所有3个熔断器state=closed，`_fail_count=0`
- 最近10个任务全部走pool路由成功
- 连接池加速效果有限：pool路径30-45秒 vs 冷启动44秒（瓶颈在API调用，不在进程启动）

**教训**：不要凭单次fallback事件推断全局状态。必须查熔断器实际state和fail_count，不能靠"之前看到过pool_exhausted"就下结论。

## SDK失败详情（5次真实失败，排除10次测试桩）

| # | 时间 | 耗时 | 错误 | 类型 |
|---|------|------|------|------|
| 1 | 05-12 18:00 | 28.7s | `'ResultMessage' object has no attribute 'subagent_results'` | SDK版本Bug |
| 2 | 05-12 18:00 | 31.5s | CLI exit=1（subprocess降级也失败） | 降级链断裂 |
| 3 | 05-13 01:00 | 6ms | `Working directory does not exist: D:\\SimonApp\\douyin-downloader` | 跨节点路径错误 |
| 4 | 05-13 01:00 | 1ms | `[Errno 2] No such file or directory`（subprocess降级也失败） | 同上 |
| 5 | 05-13 20:17 | - | pool_exhausted | 连接池耗尽（已自恢复） |

## 根因分析

### 根因1：SDK ResultMessage兼容性
`claude-code-sdk` 版本升级后字段结构变化。之前已修过一次（v0.0.25的`result`是`str|None`不是`list[TextBlock]`），但`subagent_results`属性又不存在了。

**教训**：SDK数据类字段类型必须用`inspect.signature()`验证，不能凭文档假设。每次`pip install --upgrade claude-code-sdk`后必须跑兼容性测试。

### 根因2：跨节点路径混乱
Windows路径`D:\\SimonApp\\douyin-downloader`被传给了Linux SDK。根因是Hermes在Linux上调用鲁班时，task描述中包含了Windows路径，鲁班没有做路径校验。

**修复**：SDK调用前校验workdir是否存在（`os.path.exists()`），不存在立即报错，不走降级链浪费时间。

### 根因3：小样本偏差
5次调用=2个独立任务，20%成功率不具统计意义。但暴露了降级链的脆弱性——一次SDK失败就触发3次降级尝试，总耗时60秒+。

## 守卫拦截误判分析（2026-05-14更新，311条事件）

128次block + 160次deadend_alert + 23次soft_warn

| 误判模式 | 次数 | 示例 | 应该拦截？ |
|---------|------|------|-----------| 
| /tmp/ code_ext误拦 | ~42 | SDK生成的临时脚本被硬拦截 | ❌ 临时文件 |
| SSH远程命令 | ~4 | `ssh Administrator@... "powershell ... ReadAllBytes('D:\\\\...py')"` | ❌ 远程执行 |
| base64传输 | ~3 | `echo 'IyEvdXNyL...' > /tmp/xxx.py` | ❌ 传输性质 |
| heredoc临时文件 | ~5 | `cat > /tmp/xxx.py << 'PYEOF'` | ❌ 临时文件 |
| heredoc项目代码 | ~3 | `cat > ~/doubao/doubao_client.py << 'ENDOFFILE'` | ✅ 应拦截 |
| 鲁班自身代码 | ~2 | `cat > ~/.hermes/luban/luban_monitor.py << 'PYEOF'` | ❌ 元Bug |

## 改进方案

### 方案A：守卫智能化（V7.0已实施）
- A1-A5上下文感知豁免已上线
- hard/soft/pass三级守卫已上线
- /tmp/ write_file误拦仍存在（V7.0已知残留）

### 方案B：SDK稳定性提升
1. 锁定SDK版本，升级后必须跑兼容性测试
2. 路径校验前置：`os.path.exists(workdir)` 不存在立即报错
3. ResultMessage适配层：try/except兼容不同SDK版本

## 熔断器诊断脚本（2026-05-14验证）

```python
import sys
sys.path.insert(0, "/home/simon/.hermes")

# 检查熔断器状态（注意属性名：_fail_count不是_failure_count）
from luban.circuit_breaker import CircuitBreaker
cb = CircuitBreaker("pool")
print(f"state={cb.state}, _fail_count={cb._fail_count}, _last_fail_time={cb._last_fail_time}")

# 检查daemon熔断器
from luban.luban_daemon import get_circuit_breakers
cbs = get_circuit_breakers()
for name, breaker in cbs.items():
    print(f"{name}: state={breaker.state}, fails={breaker._fail_count}")

# 查路由分布
import json
routes = {}
with open("/home/simon/.hermes/logs/luban-system.jsonl") as f:
    for line in f:
        try:
            e = json.loads(line.strip())
            if e.get("event") == "result":
                route = e.get("route", "unknown")
                routes[route] = routes.get(route, 0) + 1
        except:
            pass
print("Route distribution:", routes)
```

## 验证命令

```bash
# 查看监控报告
python3 -c "import sys; sys.path.insert(0,'/home/simon/.hermes'); from luban.luban_monitor import LubanMonitor; print(LubanMonitor().get_report())"

# 查看SDK失败详情
cat ~/.hermes/logs/luban-system.jsonl | python3 -c "
import json, sys
for line in sys.stdin:
    d = json.loads(line.strip())
    if d.get('event') in ['sdk_fail','fallback']:
        print(d.get('ts','?')[:19], d['event'], str(d.get('detail',''))[:100])
"

# 查看terminal拦截分布
cat ~/.hermes/logs/luban-guard.jsonl | python3 -c "
import json, sys
from collections import Counter
blocks = [json.loads(l) for l in sys.stdin if 'block' in l]
tools = Counter(b.get('tool') for b in blocks)
print('By tool:', dict(tools))
"
```
