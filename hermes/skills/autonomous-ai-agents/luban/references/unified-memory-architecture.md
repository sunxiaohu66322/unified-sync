# 四Agent统一记忆架构 v3

**日期**：2026-05-06
**状态**：DeepSeek三轮对抗审查通过，待实施
**审查记录**：v1→2高5中漏洞 → v2→2高3中新漏洞 → v3→全部修复通过

## 问题背景

四个AI系统各自有独立记忆，互相不通：
- Hermes 1号(Linux)：MEMORY.md + Phoenix JSON
- 鲁班/CC(Linux)：~/.claude/memory/ 17个MD文件
- Windows CC(3号)：空记忆，已有global-memory MCP(SSH→memory.db)
- Windows Hermes(3号)：独立记忆

导致：你跟Hermes说的话鲁班不知道，鲁班修bug的经验Hermes不知道。

## 架构设计

### 三层记忆金字塔

**第一层（热记忆）**：各Agent的system prompt注入（会话级，只读快照）
- Hermes：MEMORY.md + USER.md（已有，改为SQLite生成）
- Claude Code：CLAUDE.md + memory/目录（已有）
- 启动时从共享存储加载，保持不变

**第二层（温记忆）**：Phoenix共享记忆（跨会话、跨Agent可读写）
- 统一存储后端：memory.db（SQLite WAL模式）
- 所有Agent通过MCP协议访问
- 包含：事实记忆(facts)、经验记忆(L2)、知识图谱(KG)、进化记录

**第三层（冷记忆）**：会话历史+工作日志（归档查询）
- Hermes session store（已有SQLite）
- 鲁班activity.jsonl（已有）
- 按需搜索，不注入context

### SQLite Schema

```sql
-- 核心表
CREATE TABLE facts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id TEXT NOT NULL,           -- 'hermes1', 'luban', 'win_cc', 'win_hermes'
    content TEXT NOT NULL,
    category TEXT DEFAULT 'context',  -- context/project/correction/preference
    importance INTEGER DEFAULT 5,     -- 1-10, system prompt只加载>=7
    expires_at TEXT,                  -- ISO时间戳，NULL=永不过期
    visibility TEXT DEFAULT 'public', -- public/private/shared_with
    version INTEGER DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    deleted_at TEXT                   -- 软删除，非NULL=已删除
);

CREATE TABLE memory_l2 (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id TEXT NOT NULL,
    category TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL,
    deleted_at TEXT
);

CREATE TABLE kg_entities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id TEXT NOT NULL,
    name TEXT NOT NULL,
    type TEXT NOT NULL,
    properties_json TEXT DEFAULT '{}',
    version INTEGER DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    deleted_at TEXT
);

CREATE TABLE kg_relations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id TEXT NOT NULL,
    source_id INTEGER REFERENCES kg_entities(id),
    target_id INTEGER REFERENCES kg_entities(id),
    relation_type TEXT NOT NULL,
    properties_json TEXT DEFAULT '{}',
    created_at TEXT NOT NULL,
    deleted_at TEXT
);

CREATE TABLE evolution (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id TEXT NOT NULL,
    event_type TEXT NOT NULL,         -- success/failure/adaptation/route_change
    detail_json TEXT DEFAULT '{}',
    created_at TEXT NOT NULL
);

-- 索引
CREATE INDEX idx_facts_agent ON facts(agent_id);
CREATE INDEX idx_facts_importance ON facts(importance) WHERE deleted_at IS NULL;
CREATE INDEX idx_facts_category ON facts(category) WHERE deleted_at IS NULL;
CREATE INDEX idx_l2_agent ON memory_l2(agent_id);
CREATE INDEX idx_kg_entities_name ON kg_entities(name) WHERE deleted_at IS NULL;
CREATE INDEX idx_evolution_agent ON evolution(agent_id);

-- WAL模式 + busy timeout
PRAGMA journal_mode=WAL;
PRAGMA busy_timeout=5000;
```

### MCP Server改动

Phoenix MCP Server从读写JSON改为读写SQLite：
- 连接池：2个SQLite连接
- 写锁：asyncio.Lock，写操作获取锁后执行
- 写超时：10秒，超时后记录错误并丢弃
- 读操作：无需锁，可并发
- 健康检查：使用独立连接，不受写锁影响

### 各Agent接入方式

| Agent | 接入方式 | 状态 |
|-------|---------|------|
| Hermes 1号 | Phoenix插件→MCP Server→SQLite | 需改：插件通过MCP写而非直接写JSON |
| 鲁班(CC) | phoenix MCP→MCP Server→SQLite | 已有MCP配置，改后端即可 |
| Windows CC | global-memory MCP(SSH)→MCP Server→SQLite | 已有SSH连接，扩展schema即可 |
| Windows Hermes | win_hermes_task派发时注入记忆上下文 | 需改：派发时从SQLite拉上下文 |

### MEMORY.md生成策略

- 启动时立即加载上次生成的MEMORY.md（缓存）
- 后台异步从SQLite查询importance>=7且未过期的facts，生成MEMORY.md.tmp
- 生成完成后原子替换（os.replace）
- 查询限制：LIMIT 100，避免大量数据
- 下次会话启动时使用新的MEMORY.md

### 降级策略

- MCP Server不可用→Agent进入只读模式
- 不写JSON文件，彻底避免"裂脑"
- Phoenix插件降级为只读本地JSON缓存（上一次成功写入的快照）
- 记录错误日志，等待MCP Server恢复后重试

## 实施步骤

1. **扩展memory.db**：创建新表，加字段
2. **改Phoenix MCP Server**：JSON→SQLite后端，加连接池+写锁+超时
3. **迁移现有数据**：Phoenix JSON→SQLite，校验后删JSON
4. **Hermes Phoenix插件**：改为通过MCP写SQLite
5. **鲁班CC**：已有phoenix MCP，改读SQLite后端自动生效
6. **Windows CC**：已有global-memory MCP(SSH→memory.db)，扩展schema后自动可用
7. **MEMORY.md生成**：启动时从SQLite异步生成，缓存旧版本先用着

## DeepSeek审查发现的关键教训

### 并发控制
- SQLite单写者锁，多Agent同时写会SQLITE_BUSY
- 必须WAL模式 + busy_timeout + 写锁
- MCP Server作为唯一写入入口，避免直接文件访问

### 双写一致性
- MEMORY.md和SQLite双写无法原子操作
- 解决：MEMORY.md变成SQLite的"缓存"，只从SQLite生成
- 降级时只读不写，避免数据分裂

### 写入队列风险
- asyncio.Queue串行化会导致死锁（写操作等异步操作→异步操作等队列释放）
- 解决：连接池+写锁+超时，比单队列更灵活

### 上下文膨胀
- 记忆加载过多会填满上下文窗口
- 解决：importance评分+过期机制+动态加载

### SSH性能
- 局域网延迟<1ms，SSH开销可接受
- 不用ControlMaster（安全风险：连接劫持）
- 已有ServerAliveInterval=60保活

## GitHub方案参考

| 方案 | 特点 | 与我们的差异 |
|------|------|-------------|
| Eion (Go+PostgreSQL) | 多Agent共享记忆+KG+MCP | 过重，需Docker+PostgreSQL |
| MemCP (SQLite+RLM) | 24个MCP工具，专为CC设计 | 可借鉴schema和工具设计 |
| Engram (Convex云) | 云同步+向量搜索 | 我们不需要云，局域网够用 |

## 已知限制（🟢低严重性）

- agent_id权限控制暂未实现（当前所有Agent都是主人的，无需隔离）
- 向量搜索暂未实现（用关键词匹配，未来可加embedding）
- Windows Hermes的记忆注入依赖win_hermes_task派发机制
