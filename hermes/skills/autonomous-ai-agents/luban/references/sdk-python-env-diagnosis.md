# SDK Python环境诊断 (2026-05-13)

## 问题现象

SDK L0(连接池)和L1(单次调用)路径全部失败，所有任务降级到L2 subprocess。

监控报告显示SDK成功率仅30.8%(4/13)，且4次成功可能来自gateway进程内直接调用。

## 根因

`claude_code_sdk`模块只装在Hermes venv里：
```
/home/simon/.hermes/hermes-agent/venv/lib/python3.x/site-packages/claude_code_sdk/
```

但`luban_daemon.py`的shebang是`#!/usr/bin/env python3`，被系统python3调用时：
```
$ python3 -c "import claude_code_sdk"
ModuleNotFoundError: No module named 'claude_code_sdk'
```

而venv python可以：
```
$ /home/simon/.hermes/hermes-agent/venv/bin/python3 -c "import claude_code_sdk"
SDK OK, version: 0.0.25
```

## 调用链分析

| 调用场景 | Python路径 | SDK可用 | 实际路径 |
|----------|-----------|---------|---------|
| Gateway plugin内调用route_task_sync | venv python | ✅ | SDK L0/L1 |
| execute_code工具spawn子进程 | 系统/usr/bin/python3 | ❌ | L2 subprocess |
| terminal直接python3脚本 | 系统/usr/bin/python3 | ❌ | L2 subprocess |

Gateway进程本身是venv python：
```
simon 156101 ... /home/simon/.hermes/hermes-agent/venv/bin/python -m hermes_cli.main gateway run --replace
```

所以plugin内直接import luban_daemon时SDK可用。但C3模板生成的代码片段是给execute_code执行的，execute_code用系统python3。

## 修复方案

### 方案A：改shebang（推荐）
```bash
# luban_daemon.py + sdk_pool.py
sed -i '1s|#!/usr/bin/env python3|#!/home/simon/.hermes/hermes-agent/venv/bin/python3|' \
  /home/simon/.hermes/luban/luban_daemon.py \
  /home/simon/.hermes/luban/sdk_pool.py
```

### 方案B：C3模板中用venv python
C3模板代码片段改为：
```python
import sys; sys.path.insert(0, '/home/simon/.hermes')
# 强制用venv python的site-packages
sys.path.insert(0, '/home/simon/.hermes/hermes-agent/venv/lib/python3.12/site-packages')
from luban.luban_daemon import route_task_sync; ...
```

### 方案C：系统python3装SDK（不推荐）
```bash
pip3 install claude-code-sdk  # 污染系统环境
```

## 验证方法

修复后端到端验证：
```bash
python3 /tmp/test_luban_sdk.py
# 期望输出: SUCCESS: True, PATH: sdk 或 pool（不是subprocess）
```

## ruflo项目评估结论

ruflo (47.9k⭐) 是TypeScript/Node.js的Claude Code编排框架，对鲁班项目**不适用**：
1. 架构冲突：ruflo让Claude Code当主角，鲁班让Hermes当主角
2. 语言栈不兼容：TypeScript vs Python
3. 代码骨架空：很多plugin目录404，概念展示型项目
4. 三个待办问题都是Python层面具体bug，ruflo的TS编排框架不涉及

唯一可借鉴：WorkflowEngine的pause/resume概念，但鲁班已有类似机制。
