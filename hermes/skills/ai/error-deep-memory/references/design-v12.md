# error-deep-memory 技能方案 v12（实施版）

## 设计哲学

**核心场景**：Agent自己犯错/用户指出错误 → 记录教训 → 下次不再犯
**不是安全对抗**：Agent不会故意绕过约束，violates()不需要覆盖所有攻击向量
**务实原则**：层一（pre_llm_call注入）是主力，层二（pre_tool_call block）是补充，层三（transform_tool_result）是教育

## Hermes Hook验证结果

| Hook | 返回格式 | 用途 |
|------|----------|------|
| pre_llm_call | {"context": "文本"} | 层一：注入约束到LLM推理context |
| pre_tool_call | {"action": "block", "message": "原因"} | 层二：阻止约束违反 |
| transform_tool_result | {"result": "新结果"} | 层三：追加教育提醒 |
| on_session_end | 无返回 | 归档检查+AGENTS.md刷新 |

## 核心设计

### 1. 三源触发

**源一：用户纠正**（severity=high/critical）
- 用户说"不对"/"错了"/"不要这样"/"又犯了"/"我说过了"

**源二：Agent自省**
- Agent自己发现"我之前犯了这个错误"

**源三：指令执行不力**
- 用户重复3次以上指出同一件事但Agent没做/敷衍
- 处理：severity升级为critical + 层三强化

### 2. 三层防御

**层一：pre_llm_call注入（主力，约90%效果）**
- 每次LLM请求前注入top-5约束 + 匹配约束
- 归档约束也参与匹配，匹配到时标记[已归档·注意]
- 约200 tokens
- 格式：
```
## ⛔ 错误教训·勿再犯
1. [critical] 不要用python3 -c绕过鲁班修改.py文件 → 用luban_write_code
2. [high] requests访问本地API必须禁代理 → proxies={"http":None}
3. [high] 方案设计前必须先GitHub调研+网上搜索 → 不准跳过
```

**层二：pre_tool_call block（补充，约9%效果）**
- 拦截critical级约束 + 归档中severity=high且failure_class为高风险类的约束
- violates()覆盖工具：
  - terminal：检查命令中是否包含约束关键词
  - write_file/patch：检查路径是否匹配约束中的禁止路径
  - execute_code：检查code参数中是否包含约束关键词
  - 其他工具：检查所有字符串参数是否包含约束关键词（通用兜底）
- 不追求100%拦截率
- 返回{"action": "block", "message": "⛔ 违反约束：{content}"}

**层三：transform_tool_result（教育，约1%效果）**
- 同一约束violation_count>=3时触发（violation_count仅当pre_tool_call实际block时+1）
- repeat_count仅在三源触发时+1（用户纠正/Agent自省/指令执行不力）
- remind_count仅在三源触发时+1（与repeat_count同步）
- 在工具返回结果中追加教育提醒
- 仅对文本类工具结果追加（检查result是否为JSON，是则跳过）

### 3. 双通道注入

**通道A：交互会话** — pre_llm_call注入
**通道B：cron agent** — AGENTS.md段（on_session_end时刷新）

### 4. 归档策略

- 归档约束从top-5常驻注入中移除
- **归档约束在pre_llm_call中参与匹配**
  - 匹配到时注入[已归档·注意]标记
- **归档约束在pre_tool_call中也参与拦截**
  - 条件：原severity=high 且 failure_class属于高风险类
  - 高风险failure_class = data_loss / file_corruption / bypass_safety / logic_corruption / infinite_loop
  - 即：覆盖主人三大风险（改A坏B=logic_corruption, 数据毁灭=data_loss/file_corruption, 死循环=infinite_loop）
- **误杀自愈机制**（修复v12-A）：
  - 同一归档约束在单次会话中连续block超过2次 → 自动挂起该约束（本次会话内不再拦截）
  - 挂起时在pre_llm_call中注入"[已挂起·可能过时·如确认错误请说'忘了这个约束']"
  - 用户可说"忘了这个约束"/"删除约束:xxx" → 直接删除或停用
  - **挂起仅限本次会话**：on_session_end时清除所有挂起状态，下次会话约束恢复生效
  - **反复挂起需用户确认**：若同一归档约束在连续3次会话中均被挂起 → 标记为pending_superseded + 在下次会话pre_llm_call中注入"[该约束可能过时，是否删除？说'忘了这个约束'确认]"，需用户明确确认后才永久停用
- 如果Agent仍执行错误操作 → on_session_end时自动取消归档+severity提升
- 归档条件：remind_count>20 且 >90天未再犯 且 severity≠critical
- remind_count仅在三源触发时+1（用户纠正/Agent自省/指令执行不力），pre_llm_call注入不增加remind_count
- critical级别永不归档

### 5. top-5选择算法（修复V11-2）

1. severity=critical的约束优先（最多3条，按last_reminded_at升序）
2. severity=high的约束按last_reminded_at升序（优先提醒最久未提醒的）
3. 若当前会话有匹配的约束，额外注入1-2条（不占top-5位）
4. 总计不超过7条（约200 tokens）

### 6. failure_class完整列表

| failure_class | 说明 | 归档后是否参与层二拦截 |
|---------------|------|----------------------|
| data_loss | 数据丢失/删除 | ✅ 是 |
| file_corruption | 文件损坏/覆盖 | ✅ 是 |
| bypass_safety | 绕过安全机制 | ✅ 是 |
| logic_corruption | 改A坏B/逻辑异常 | ✅ 是 |
| infinite_loop | 死循环/无限调用 | ✅ 是 |
| encoding | 编码问题 | ❌ 否 |
| proxy_issue | 代理配置错误 | ❌ 否 |
| wrong_tool | 用错工具 | ❌ 否 |
| skip_step | 跳过必要步骤 | ❌ 否 |
| other | 其他 | ❌ 否 |

### 7. 指令升级机制

1. 第1次：记录为normal约束
2. 第2次：severity升级为high
3. 第3次：severity升级为critical + 层三强化
4. 如果仍无法解决 → 建议主人开新对话（仅建议）

### 8. 错误约束结构

```sql
CREATE TABLE constraints (
    id TEXT PRIMARY KEY,
    content TEXT NOT NULL,
    why_bad TEXT,
    better_alternative TEXT,
    failure_class TEXT NOT NULL,
    severity TEXT NOT NULL DEFAULT 'high',
    source TEXT NOT NULL DEFAULT 'user_correction',
    status TEXT NOT NULL DEFAULT 'confirmed',
    evidence TEXT,
    source_session TEXT,
    created_at REAL NOT NULL,
    last_reminded_at REAL,
    remind_count INTEGER DEFAULT 0,
    repeat_count INTEGER DEFAULT 0,
    violation_count INTEGER DEFAULT 0,
    superseded_by TEXT
);
```

### 9. Plugin实现

**路径**：`~/.hermes/plugins/error-deep-memory/`

**4个hook**：
1. `pre_llm_call` — 层一：注入约束（主力）
2. `pre_tool_call` — 层二：block违反（补充）
3. `transform_tool_result` — 层三：教育提醒
4. `on_session_end` — 归档检查+AGENTS.md刷新

### 10. 白名单与递归保护

- 白名单：error_constraints.db读写、AGENTS.md刷新、查询约束
- 检查函数不触发hook（内部SQLite操作不经过工具调用）
- 指令升级最多2次

### 11. 注入预算

- pre_llm_call：约200 tokens（最多7条约束）
- pre_tool_call：不占预算
- transform_tool_result：约50 tokens
- AGENTS.md：约200-300字符

### 12. 生命周期

- 创建→升级→指令升级→替代→归档→恢复
- 上限100条confirmed

### 13. 实施步骤

1. 创建plugin目录 + error_constraints.db
2. 编写error_constraints.py（CRUD+查询+匹配+归档）
3. 编写plugin.yaml + __init__.py（4个hook）
4. 实现violates()简单模式匹配
5. 实现AGENTS.md刷新
6. 迁移初始数据（如"方案设计前必须GitHub调研"）
7. 测试三层防御
8. 回滚脚本