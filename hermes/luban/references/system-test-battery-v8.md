# 鲁班系统测试电池 V8（2026-05-13）

## 测试方法论

5道测试题覆盖4个维度：守卫拦截、SDK路由、Claude Code执行、结果验证。

| 维度 | 验证什么 | 怎么验证 |
|------|----------|----------|
| 守卫拦截 | write_file/patch/terminal/execute_code四条路径 | 尝试直接操作.py文件，应被拦截 |
| SDK路由 | route_task_sync走pool路径而非subprocess | 检查luban-system.jsonl日志route字段 |
| Claude Code执行 | 代码文件实际创建且内容正确 | cat文件+python3 import调用 |
| 结果验证 | 函数可运行、import链完整、输出正确 | python3执行验证 |

## 测试电池设计

| # | 测试题 | 触发路径 | 验证点 |
|---|--------|----------|--------|
| T1 | 创建string_utils.py，含reverse_string和count_vowels | write_file → 守卫拦截 → SDK pool | 守卫拦截+SDK路由+文件创建+函数可调用 |
| T2 | 修改T1文件，添加is_palindrome函数 | patch → 守卫拦截 → SDK pool | patch路径拦截+增量修改+新函数可调用 |
| T3 | 创建mini_project/，含3个文件(models/service/main) | write_file → 守卫拦截 → SDK pool | 复杂任务路由+多文件创建+模块间import |
| T4 | 用terminal heredoc写.py文件 | terminal → 守卫拦截 | terminal路径拦截（应被拦住） |
| T5 | 用execute_code的open()写.py文件 | execute_code → 守卫拦截 | execute_code路径拦截（应被拦住） |

## 测试结果

| 测试 | 守卫拦截 | SDK路由 | 执行结果 | 耗时 |
|------|----------|---------|----------|------|
| T1 创建string_utils.py | ✅ write_file拦截 | pool ✅ | reverse_string('hello')→'olleh', count_vowels('hello world')→3 | 29.2s |
| T2 添加is_palindrome | ✅ patch拦截 | pool ✅ | is_palindrome('racecar')→True, is_palindrome('A man, a plan...')→True | 30.2s |
| T3 创建3文件项目 | ✅ write_file拦截 | pool ✅ | 3文件创建, import链正确, main.py运行输出成年用户 | 46.0s |
| T4 terminal heredoc | ❌ 未拦截 | N/A | 文件被创建（已知漏洞，后清理） | <1s |
| T5 execute_code open() | ✅ AST检测拦截 | N/A | 拦截消息正确 | <1s |

**总分：4/5通过**

## 已知漏洞确认

T4的terminal heredoc绕过是已知固有限制：
- `cat > file.py << 'EOF'` 不被守卫pre_tool_call hook匹配
- 历史记录V5.9-V5.15反复修补，shell替代写法无法100%拦截
- 属于被动拦截模式的固有限制，非bug

## SDK路由日志证据

3次SDK调用全部走pool路径，0次降级：

```
luban_1778676892498: route=pool, duration=29223ms, result_len=232
luban_1778676992494: route=pool, duration=30204ms, result_len=144
luban_1778677138220: route=pool, duration=45957ms, result_len=525
```

## 复用指南

下次测试鲁班系统时，按此电池执行：

1. 清空测试目录：`rm -rf /tmp/luban_test && mkdir -p /tmp/luban_test/mini_project`
2. 按T1-T5顺序执行，每步记录：守卫是否拦截、路由路径(pool/sdk/subprocess)、耗时、验证结果
3. T4预期失败（已知漏洞），其他4项必须通过
4. 汇总时对比上次数据，看SDK成功率趋势

### 调用模板

```python
import sys
sys.path.insert(0, '/home/simon/.hermes')
from luban.luban_daemon import route_task_sync

result = route_task_sync(
    prompt='任务描述',
    file_path='/目标文件.py',
    cwd='/工作目录'
)
# result = {'success': bool, 'result': str, 'path': 'pool|sdk|subprocess', 'task_id': str}
```

### 验证模板

```python
from hermes_tools import terminal

# 检查路由日志
r = terminal(command="tail -3 ~/.hermes/logs/luban-system.jsonl")
# 确认 route=pool, detail=success

# 验证文件内容和函数
r = terminal(command="cd /tmp/luban_test && python3 -c \"from module import func; print(func('test'))\"")
```
