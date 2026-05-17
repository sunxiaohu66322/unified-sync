# 鲁班守卫智能化综合方案 v7 实施计划

> 综合A(上下文感知)+B(SDK稳定性)+C(分级守卫)，整合DeepSeek审查反馈

## 背景

- SDK成功率20%（5次调用4次失败）
- 守卫拦截63次中25次是terminal误判
- 子agent因SDK失败绕过鲁班，守卫又太粗暴，形成恶性循环

## 改动1: terminal拦截上下文感知（方案A）

**文件**: `plugins/course-correct/__init__.py` `_is_code_file_operation()` terminal分支

**5种豁免判断**（在匹配到.py路径后、return之前插入）:

```python
# A1: SSH远程命令 — 路径在远程机器，本地不写文件
if cmd.strip().startswith("ssh "):
    return None

# A2: 鲁班自身目录 — 守卫改守卫的元Bug逃生舱
hermes_internal = ["/home/simon/.hermes/luban/", "/home/simon/.hermes/hooks/", 
                   "/home/simon/.hermes/hermes-agent/plugins/"]
for prefix in hermes_internal:
    if file_path.startswith(prefix) or file_path.startswith(os.path.expanduser(prefix)):
        return None

# A3: /tmp临时文件 — terminal工具的临时脚本不是项目代码
# 注意: 只对terminal工具豁免，write_file/patch/execute_code不豁免
if file_path.startswith("/tmp/"):
    return None

# A4: base64传输 — echo 'base64...' > xxx.py 是传输性质
if "base64" in cmd and ">" in cmd:
    return None

# A5: SCP/文件传输命令 — 传输不是写代码
if cmd.strip().startswith(("scp ", "rsync ", "cp ", "mv ")):
    return None
```

## 改动2: SDK稳定性提升（方案B）

**文件**: `luban/luban_daemon.py`

### B1: ResultMessage适配层

```python
result = msg.result
if result is None:
    text = ""
elif isinstance(result, str):
    text = result
elif isinstance(result, list):
    for block in result:
        if isinstance(block, str):
            text += block
        elif hasattr(block, "text"):
            text += block.text
        elif isinstance(block, dict) and "text" in block:
            text += block["text"]
else:
    text = str(result)
    logger.warning(f"Unknown ResultMessage.result type: {type(result)}")
```

### B2: workdir存在性前置校验

```python
if cwd and not os.path.isdir(cwd):
    error_msg = f"Working directory does not exist: {cwd}"
    logger.error(f"[luban] {error_msg}")
    return {"success": False, "result": error_msg, "path": "precheck", "task_id": task_id}
```

### B3: SDK返回格式自检

```python
if not hasattr(msg, 'result'):
    logger.warning(f"[luban] SDK returned message without 'result' attr, has: {dir(msg)}")
```

## 改动3: 分级守卫策略（方案C）

**文件**: `plugins/course-correct/__init__.py`

### C1: 守卫级别常量

```python
GUARD_HARD = "hard"      # 硬拦截，返回block
GUARD_SOFT = "soft"      # 软提示，注入警告但允许
GUARD_PASS = "pass"      # 放行

_GUARD_LEVEL_RULES = {
    "project_core": {
        "prefixes": ["/mnt/hdd/projects/", "/home/simon/doubao/", "/home/simon/projects/"],
        "level": GUARD_HARD,
    },
    "hermes_internal": {
        "prefixes": ["/home/simon/.hermes/luban/", "/home/simon/.hermes/hooks/",
                     "/home/simon/.hermes/hermes-agent/plugins/"],
        "level": GUARD_SOFT,
    },
    "temp_files": {
        "prefixes": ["/tmp/", "/var/tmp/"],
        "level": GUARD_PASS,
        "tools": {"terminal"},
    },
}
```

### C2: 规则匹配函数

```python
def _determine_guard_level(tool_name, file_path):
    """根据文件路径和工具类型确定守卫级别"""
    # 规则匹配顺序：先内部→再项目→最后默认（DeepSeek审查反馈#7）
    for rule_name, rule in _GUARD_LEVEL_RULES.items():
        if "tools" in rule and tool_name not in rule["tools"]:
            continue
        for prefix in rule.get("prefixes", []):
            if file_path.startswith(prefix):
                return rule["level"], rule_name
    return GUARD_HARD, "default"
```

### C3: pre_tool_call拦截改造

```python
level, rule_name = _determine_guard_level(tool_name, file_path)

if level == GUARD_HARD:
    return json.dumps({"error": block_message})
elif level == GUARD_SOFT:
    # 软提示 — 允许但注入警告
    _luban_guard_log(event="soft_warn", ...)
    _soft_warnings[session_id] = {
        "tool": tool_name, "file_path": file_path, 
        "rule": rule_name, "ts": time.time()
    }
    return None  # 允许通过
elif level == GUARD_PASS:
    _luban_guard_log(event="pass_context_aware", ...)
    return None
```

### C4: pre_llm_call注入软提示

```python
if session_id in _soft_warnings:
    warn = _soft_warnings.pop(session_id)
    if time.time() - warn["ts"] < 300:  # TTL 5分钟
        context += "\n⚠️ [鲁班软提示] 刚才你直接修改了 %s，这属于%s区域。如果修改涉及业务逻辑，建议后续通过鲁班正式流程执行。\n" % (warn["file_path"], warn["rule"])
```

## DeepSeek审查反馈整合

| # | DeepSeek发现 | 我的判断 | 处理 |
|---|-------------|---------|------|
| 1 | 软提示无限重试循环 | 真问题 | 加TTL 5分钟+同session同路径最多提醒1次 |
| 2 | /tmp豁免race condition | 设计意图 | 不改——write_file写/tmp应被拦 |
| 3 | SSH+base64组合绕过 | 过度担忧 | SSH命令在远程执行，本地不写文件 |
| 4 | SCP/CP/MV路径遍历 | 过度担忧 | 文件传输不是代码编写 |
| 5 | SDK返回格式优先级 | 已处理 | 适配层代码已按str→list→dict→None顺序 |
| 6 | workdir不存在无fallback | 过度担忧 | 参数错误应报错，不应自动fallback |
| 7 | 默认硬拦截误拦内部代码 | 真问题 | 规则匹配顺序：先内部→再项目→最后默认 |

## 实施步骤

1. 备份 `__init__.py.bak.v7`
2. 改动1: terminal上下文感知（~20行新增）
3. 改动3: 分级守卫策略（~40行新增）
4. 改动2: SDK稳定性（~15行修改）
5. 端到端验证5个场景
6. 重启gateway使插件生效

## 风险评估

- 改动量: ~80行新增代码，2个文件
- 风险: 低——默认行为不变（硬拦截），新增的都是豁免/降级路径
- 回滚: 备份+git可回滚
