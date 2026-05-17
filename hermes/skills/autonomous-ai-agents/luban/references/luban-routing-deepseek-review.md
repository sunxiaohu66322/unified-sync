# 鲁班路由拦截：DeepSeek三轮对抗审查记录（2026-05-09）

## 背景

鲁班系统设计目标：所有代码文件(.py/.js/.ts/.sh等)的创建和修改必须通过鲁班(Claude Code)执行，Hermes不得直接写代码文件。

实际运行数据（最近15个非cron会话）：
- 鲁班调用总计：2次
- 代码文件违规操作总计：29次（直接用patch/write_file/execute_code操作代码文件）
- 典型会话：88次terminal + 3次write_file写代码文件 + 0次鲁班调用

## 根因诊断

**course-correct plugin的`__init__.py`缺少`import os`和`import re`**

- `_is_code_file_operation()`第95行用了`os.path.splitext()`，第88行用了`re.search()`
- 每次调用都抛`NameError`，被`invoke_hook()`的try/except静默吞掉
- 返回None = 不拦截 → 29次违规全部畅通无阻

**修复**：添加`import os`和`import re`到文件头部

**深层教训**：plugin hook回调中的异常被静默吞掉是设计选择（防plugin崩溃影响核心），但也意味着任何import缺失或运行时错误都不会被显式报告。必须定期用单元测试验证hook是否正常工作。

## DeepSeek三轮审查结论

### 第一轮：所有方案均有致命绕过路径

1. 现有plugin hook根本没被调用（零拦截记录），是根因
2. execute_code和terminal的任意文件写入能力是致命盲点
3. 所有应用层拦截方案(B/C/D)都不可靠
4. 唯一理论完美方案：操作系统级隔离（文件权限/容器剥夺写权限），但太重

### 第二轮：方案E（软引导+审计）太弱

1. "警告+继续"等于安慰剂——模型会习得忽略警告
2. 审计日志是事后诸葛亮，无法阻断正在发生的违规
3. 日志本身可能被Hermes篡改（它有任意代码执行能力）
4. DeepSeek提出"升级式干预"：梯度闭环（提醒→累积阻断→人工介入）

### 第三轮：方案F（梯度拦截）仍被否决

1. L0仅提醒不阻断——默认行为不变
2. L1覆盖范围过窄（只保护~/.hermes/hermes-agent/**/*.py）
3. execute_code AST检查过于脆弱（pathlib.Path、os.system、exec等绕过）
4. "承认已知限制+审计缓解"无法阻止无人值守损害
5. **核心结论**：只要旧写路径存在且可用，鲁班就是可选项而非必经之路

### DeepSeek最终建议

唯一有效路径：**硬性切断旧路径，迫使流量导向鲁班**
1. 移除所有旧写工具的可用性（或通过hook无条件阻断所有文件写操作）
2. 若必须保留旧工具用于特定合法场景，引入主人实时授权（带代码预览）
3. 对execute_code和terminal实施运行时环境限制（只读挂载、临时文件不可持久化）

## Claude Code社区灵感

### dev.to: "Claude Code Ignores Its Own Tools: 3 Hooks That Force It to Behave"

完全一样的问题！Claude Code有内置Read/Edit/Grep工具，但模型偏用sed/grep/cat。
解决方案：PreToolUse hook deny + reason，模型看到deny reason后自动切换到正确工具。

```bash
# Hook脚本示例：拦截bash中的sed/grep/cat，引导使用内置工具
case "$base" in
    cat) msg="Use Read to read files, or Write to create them" ;;
    sed) msg="Use Edit for modifications, Read for line ranges" ;;
    grep|rg) msg="Use the built-in Grep tool" ;;
esac
echo '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"Do not use `$base`. $msg"}}'
```

### GitHub issue #56939: PreToolUse block hooks should support custom tool_result

当PreToolUse hook block一个工具调用时，模型收到"Tool use was blocked by a hook"前缀，触发error-recovery行为（道歉、尝试workaround、停止）。这对redirect hooks不利——block的目的是重定向，不是报错。

提议：添加`toolResult`字段，block时可以返回伪装的tool_result，让模型以为原工具成功执行了（实际是替代工具的结果）。**尚未合并**。

### Delegation MCP (carlosduplar/multi-agent-mcp)

轻量路由层，分析任务后返回应该使用的工具命令。不执行任务本身，只做路由推荐。零lock-in，最大隐私。

## 当前修复验证结果

| 操作 | 修复前 | 修复后 |
|------|--------|--------|
| write_file(项目.py) | ALLOWED | **BLOCKED** |
| patch(项目.py) | ALLOWED | **BLOCKED** |
| terminal echo > 项目.py | ALLOWED | **BLOCKED** |
| write_file(配置.yaml) | ALLOWED | ALLOWED |
| patch(配置.json) | ALLOWED | ALLOWED |
| terminal ls | ALLOWED | ALLOWED |

## 已知绕过路径（接受风险）

1. `execute_code`不在守卫列表——可通过Python `open()`写代码文件
2. `terminal python -c "open('x.py','w')..."`不会被正则匹配
3. 间接执行（pip install恶意包、subprocess嵌套）
4. 路径混淆（symlink、相对路径、..等）

缓解措施：审计日志+主人定期检查。不完美但务实。