# task-tree-sync v3.3 CRITICAL BUG — 诊断报告

**日期**: 2026-05-09 21:52
**发现人**: Hermes (会话 `20260509_214953_69240e`)
**状态**: 🔴 CRITICAL — plugin从第一天起就是死的

---

## 症状

1. plugin已注册并加载，`gateway.log`确认hooks全部注册成功
2. 多次会话没有任何`[TaskStatus]`注入
3. `~/.hermes/task_trees/` 下没有任何活跃lineage文件
4. 任务从未被追踪，同样的问题在4个会话里反复出现

---

## 根因：被动触发机制的依赖倒置

### 代码路径分析

**`_on_pre_llm_call`（第705行）**：
```python
def _on_pre_llm_call(...) -> Optional[Dict[str, Any]]:
    # 1. 调用_build_compact_injection
    status = _build_compact_injection(session_id)
    #   → 如果没有活跃lineage，返回None
    #   → parts为空，不注入任何内容
```

**`_build_compact_injection`（第447行）**：
```python
def _build_compact_injection(session_id: str = "") -> Optional[str]:
    lineage_id = _find_active_lineage(store)
    if not lineage_id:
        return None   # ← 新会话永远走这里，直接返回None
```

**`_find_active_lineage`（第151行）**：
```python
def _find_active_lineage(store) -> Optional[str]:
    # 检查内存_session_lineage_id
    # → 初始为None
    # 检查store里有没有last_active lineage
    # → 新会话没有任何lineage文件
    # → 返回None
```

**`_sync_todos_to_tree`（第237行）** — 唯一能创建lineage的地方：
```python
def _sync_todos_to_tree(store, todos: List[Dict], session_id: str) -> None:
    lineage_id = _get_or_create_lineage(store, session_id, todos)
    #   → 但这个函数只从_on_post_tool_call调用
    #   → 而_on_post_tool_call只在todo工具被调用时触发
    #   → 新会话第一轮根本没有todo调用
```

### 死循环链路

```
新会话开始
  ↓
on_session_start → 只检查已有lineage，不创建新的
  ↓
用户第一句话 → pre_llm_call → _build_compact_injection → 无lineage → 返回None
  ↓
AIAgent回应 → 无todo调用（没有机制强制第一轮必须用todo）
  ↓
post_tool_call → 根本没触发（没有todo工具调用）
  ↓
_sync_todos_to_tree → 从未执行
  ↓
没有lineage创建 → 下一轮pre_llm_call → 还是没有 → 永远空循环
```

---

## 证据

### 1. 日志只有注册，没有执行

```bash
$ grep 'task-tree-sync' ~/.hermes/logs/agent.log
2026-05-09 20:59:37,312 INFO ... [task-tree-sync v3.2] hooks registered...
2026-05-09 21:12:10,687 INFO ... [task-tree-sync v3.2] hooks registered...
2026-05-09 21:32:37,143 INFO ... [task-tree-sync v3.2] hooks registered...
# 只有注册日志，零条执行日志（Created lineage / Compact injection / Sync failed等）
```

### 2. lineage文件

```bash
$ ls ~/.hermes/task_trees/lineage_*.json
# 无输出 — 没有任何活跃lineage

$ ls ~/.hermes/task_trees/archive/*.json
0b6c7fb1-597e-4e14-aea0-1af4450b8ca1.json  # 5月9日12:17的测试归档
```

### 3. 对话反复出现同样问题

| 会话 | 时间 | 问题 |
|------|------|------|
| 20260507_002031 | 05-07 00:20 | 首次提出9977简约界面需求 |
| 20260509_063651 | 05-09 06:36 | 9977队列bug+上传持久化 |
| 20260509_092935 | 05-09 09:29 | v8修复，但还有2个bug |
| 20260509_133929 | 05-09 13:39 | 持久化+自动过滤+去重 |
| 20260509_214953 | 05-09 21:49 | **同一问题，第5次重新描述** |

---

## 修复方案

### 方案A（推荐）：修改`_on_pre_llm_call`，首轮+无lineage时从用户消息主动创建lineage

**位置**：`~/.hermes/hermes-agent/plugins/task-tree-sync/__init__.py` 第705行

**逻辑**：
```python
# 在_build_compact_injection返回None后，追加：
if is_first_turn and not lineage_id and user_message:
    # 从用户消息提取任务标题
    title = user_message[:100].strip()
    # 主动创建root lineage
    store = _import_store()
    root = store.create_lineage(title=title, session_id=session_id)
    _session_lineage_id = root.lineage_id
    # 然后重新调用_build_compact_injection
    status = _build_compact_injection(session_id)
```

**优点**：不需要改Hermes核心，纯plugin内部解决
**缺点**：首轮就创建lineage，但还没有具体任务拆解

### 方案B：修改Hermes核心，强制第一轮必须先调用`todo`

**位置**：需要改`run_agent.py`的对话循环入口

**逻辑**：在第一轮LLM调用前，检查是否已有todo，如果没有就强制生成一个

**优点**：彻底解决问题
**缺点**：需要改核心代码，gateway重启后可能丢失

---

## 验证方法（修复后）

```bash
# 1. 开新会话，说"接续"或提出多步骤任务

# 2. 检查lineage文件是否创建
ls ~/.hermes/task_trees/lineage_*.json

# 3. 检查日志是否有Created lineage
grep 'Created lineage' ~/.hermes/logs/agent.log

# 4. 检查是否有TaskStatus注入
grep 'TaskStatus' ~/.hermes/logs/agent.log

# 5. 故意说一个不相关的话题，验证心跳提醒是否出现
```

---

## 影响评估

- **任务追踪**: 完全失效
- **跑偏监控**: 完全失效  
- **层级收束**: 完全失效
- **预算控制**: 完全失效（依赖TaskStatus注入）
- **接续分析**: 完全失效（依赖lineage）

**结论**：整个task-closure-guard系统从部署第一天起就是展示品，不是生产系统。
