# 任务树系统 v6.1 — 完整三层架构规格

## 架构总览

```
Hermes主脑（最佳路径）
  ├── TaskTreeAgent（推理层，可选但推荐）
  │   ├── decompose() → MiniMax拆解
  │   ├── complete_task() → 推进+统一retry
  │   ├── resume() → 恢复上下文
  │   ├── closure_check() → 纯代码收束检查（不调LLM）
  │   ├── check_alerts() / acknowledge_alert()
  │   └── block_task() → 标记等待外部输入
  ↓
task_tree_store.py（哑存储，filelock+乐观并发）
  ↑
task_tree_daemon.py（兜底路径，systemd常驻，5分钟扫描）
  ├── stale检测→pending恢复→escalation→最终cancel
  ├── auto_complete建议（pending_auto_complete状态）
  ├── current_task指针失效检测
  └── conflict文件检测（不合并，只alert）
```

核心原则：LLM是最佳路径，daemon是兜底路径。LLM不参与也不会崩。

---

## Store层 — task_tree_store.py (512行)

路径: `~/.hermes/task_trees/task_tree_store.py`

### 数据结构

#### TaskNode
| 字段 | 类型 | 说明 |
|------|------|------|
| id | str(UUID) | 唯一标识 |
| parent_id | str\|None | 父节点ID，根节点为None |
| lineage_id | str | 所属lineage，跨会话不变 |
| title | str(≤200) | 任务标题 |
| status | str | pending/in_progress/completed/cancelled/pending_auto_complete/blocked |
| source | str | user_initiated/agent_created（后端判定） |
| session_id | str | 创建时的会话ID（仅记录） |
| depth | int | 层级深度(0-5) |
| created_at | str(ISO) | 创建时间 |
| updated_at | str(ISO) | 更新时间 |
| notes | str(≤2000) | 备注 |

#### TaskTreeFile (JSON文件结构)
| 字段 | 类型 | 说明 |
|------|------|------|
| lineage_id | str | 主索引 |
| version | int | 乐观并发版本号 |
| root_task | dict(TaskNode) | 根节点 |
| nodes | list[dict] | 所有节点（含根） |
| current_task_id | str | 当前活动任务指针 |
| created_at | str(ISO) | 创建时间 |
| updated_at | str(ISO) | 更新时间 |

### 合法状态

| 状态 | 含义 | 谁设置 |
|------|------|--------|
| pending | 等待执行 | 创建时/daemon恢复 |
| in_progress | 执行中 | agent/主脑 |
| completed | 已完成 | agent/主脑/daemon(超时确认) |
| cancelled | 已取消 | agent/主脑/daemon(escalation) |
| pending_auto_complete | 所有子任务完成，等待确认 | daemon建议 |
| blocked | 等待外部输入，daemon不标记stale | agent/主脑 |

### 核心API

#### create_lineage(title, session_id, notes="") → TaskNode
- 创建新lineage(UUID作lineage_id)
- 创建根TaskNode(depth=0, source=user_initiated)
- 保存JSON文件，更新.last_active
- 输入清洗: title≤200, notes≤2000, Unicode Cc/Cf剥离+NFC规范化+指令关键词[REDACTED]

#### add_task(parent_id, title, session_id, notes="", source="agent_created") → TaskNode
- 在parent下添加子任务
- source自动判定: parent是user_initiated且depth<2→子任务也是user_initiated，否则agent_created
- 深度检查: depth≤5, 节点数检查: nodes≤50

#### update_status(task_id, new_status, session_id="") → dict
- 更新状态
- completed时触发get_next_task逐层回退
- 返回: {"task": node, "next_task": node_or_None, "auto_completed": [parent_ids]}

#### get_next_task(completed_task_id, tree=None, _depth=0) → TaskNode|None
- 后端状态机强制逐层回退:
  1. _depth>10→None（防无限递归）
  2. 无parent→None（主任务完成）
  3. 有active兄弟→返回第一个
  4. 有cancelled兄弟→返回parent让AI决定
  5. 全completed→标记parent completed，递归向上1层

#### resume_lineage(lineage_id=None, session_id=None) → dict
- 恢复逻辑: lineage_id直接用 → .last_active读 → 扫描按updated_at排序
- 返回: {lineage_id, root_task, current_task, active_tasks}

#### Alerts API
- create_alert(type, lineage_id, message, severity="info") → dict
- check_alerts() → list (未确认的alerts)
- acknowledge_alert(alert_id) → None
- cleanup_old_alerts(days=7)

### 持久化机制

- 乐观并发控制: filelock(timeout=10s) → 重新读检查version → 未变写入 → 已变retry 3次 → 仍冲突保存为conflict文件
- 原子写入: .tmp → os.replace() → chmod 0o600
- 永不自动删除数据: best-effort加载 + recovery_mode标记
- 文件权限0o600，目录权限0o700

### 硬限制
- 最大深度: 5层
- 最大节点数: 50个
- 标题: ≤200字符
- 备注: ≤2000字符

---

## Agent层 — task_tree_agent.py (273行)

路径: `~/.hermes/task_trees/task_tree_agent.py`

### MiniMax配置
- API: `https://api.minimax.chat/v1/text/chatcompletion_v2`
- 模型: `MiniMax-Text-01`（默认，可通过MINIMAX_MODEL环境变量覆盖）
- 温度: 0.3, max_tokens: 2048
- 仅用于decompose()，其他方法不调LLM

### 核心方法

#### decompose(title, notes="") → dict
- 创建lineage + 调MiniMax拆解为3-8个子任务
- MiniMax不可用时: 仅创建根任务，返回warning
- 返回: {lineage_id, root_id, subtasks: [{id, title}], warning?}

#### complete_task(task_id, notes="") → dict
- 统一retry逻辑(3次, 0.5s递增backoff)
- 委托store.update_status，自动触发逐层回退

#### resume(lineage_id=None) → dict
- 委托store.resume_lineage

#### closure_check(lineage_id) → dict
- **纯代码逻辑，不调LLM**
- 检查3类问题:
  1. parent_not_closed: 子任务全完成但父任务未完成
  2. stale_pointer: current_task_id指向已完成/取消的节点
  3. auto_complete_pending: pending_auto_complete节点等待确认
- 返回: {lineage_id, issues: [...], total_nodes, completed}

#### check_alerts() → list / acknowledge_alert(alert_id)
- 委托store的alerts API

#### block_task(task_id, reason="") → dict
- 标记为blocked，daemon不会标记stale

### LLM响应解析（三级降级）
1. 直接json.loads
2. 提取```json ... ```块
3. 找第一个[到最后一个]

---

## Daemon层 — task_tree_daemon.py (260行)

路径: `~/.hermes/task_trees/task_tree_daemon.py`
Systemd: `task-tree-daemon.service` (user unit, enabled, 5分钟间隔)

### 梯度恢复机制

| 超时 | 动作 |
|------|------|
| 30分钟 | 标记stale + 生成alert |
| 60分钟 | 自动恢复为pending + alert |
| 24小时 | 自动cancel + escalation alert |
| 7天 | pending_auto_complete自动确认 |
| 7天 | 旧alert自动确认 |
| 7天 | conflict文件清理 |

### 扫描内容
1. **Stale检测**: in_progress超30分钟→alert, 超60分钟→恢复pending (blocked豁免)
2. **Escalation**: 从daemon恢复的pending超24小时→自动cancel
3. **Auto-complete检测**: 所有子任务完成的父节点→标记pending_auto_complete+alert
4. **pending_auto_complete超时**: 7天无人确认→自动completed
5. **current_task指针失效**: 指向completed/cancelled节点→alert
6. **Conflict文件检测**: 不合并，只alert

### CLI
```bash
python3 task_tree_daemon.py --once    # 单次扫描
python3 task_tree_daemon.py --loop    # 持续运行
systemctl --user status task-tree-daemon
```

---

## 关键设计决策

| 决策 | 原因 |
|------|------|
| daemon独立于LLM | LLM可以忽略建议，但daemon的修复是强制的 |
| 优先通知→等待→强制 | daemon不立即强制，有梯度超时 |
| conflict文件不合并 | 宁可丢写入也不冒数据损坏风险 |
| alert基于确认而非读取 | 防止alert被读取后永久消失 |
| blocked状态豁免stale | 等待外部输入的任务不应被标记stale |
| closure_check不调LLM | 避免API依赖，纯代码逻辑更可靠 |
| MiniMax仅用于decompose | 拆解需要推理，其他操作用代码更可靠 |

## 已知限制

1. **强制执行缺口**: complete_task返回next_task建议，主脑可能忽略。daemon兜底但延迟30-60分钟。
2. **并发冲突**: 乐观并发在高并发下可能产生conflict文件，需手动合并。
3. **SIGKILL/os._exit()**: atexit不覆盖，可能丢失最后一次保存。
4. **旧SQLite数据**: `task_tree.db`(171行, channel-based schema)与JSON格式不兼容，需迁移或废弃。
5. **Prompt injection残留**: LLM无法可靠区分数据和指令，多层防御降低但不完全消除。

## 集成状态（待完成）

- [ ] monkey-patch注入Hermes todo工具
- [ ] AGENTS.md注入bootstrap加载指令
- [ ] cli.py resume流程加载任务树
- [ ] run_agent.py注册atexit保存
- [ ] 旧SQLite数据迁移/废弃决策
