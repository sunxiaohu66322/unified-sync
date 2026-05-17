# Phoenix safe_json_writer 与 sys.path 冲突

## 问题背景

4轮安全加固共发现12个🔴漏洞，其中第3轮和第4轮聚焦Phoenix JSON并发写入问题。
修复方案为外挂型safe_json_writer，不侵入Phoenix/Hermes源码。

## sys.path 冲突（2026-05-07发现并修复）

### 根因

`~/.hermes/phoenix/`目录下同时存在：
- `phoenix.py` — Phoenix主类文件（27KB）
- `phoenix/` — Python包目录（有`__init__.py`，含core/memory/router等子模块）

当PHOENIX_DIR(`/home/simon/.hermes/phoenix`)在sys.path中时，Python优先解析`phoenix.py`为模块，
导致`from phoenix.memory import ...`报`"phoenix is not a package"`。

### 原插件代码（有bug）

```python
for _p in [str(HERMES_HOME), str(PHOENIX_DIR)]:
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)
```

insert(0,...)后插入的排更前，实际顺序：PHOENIX_DIR > HERMES_HOME > ...
→ Python先找到`/home/simon/.hermes/phoenix/phoenix.py`，把phoenix解析为文件模块

### 修复后代码

```python
_p = str(HERMES_HOME)
if Path(_p).exists() and _p not in sys.path:
    sys.path.insert(0, _p)
```

只加HERMES_HOME，Python把`/home/simon/.hermes/phoenix/`识别为包，`from phoenix.xxx`正常工作。

### 验证矩阵

| sys.path内容 | `from phoenix.memory` | 说明 |
|-------------|----------------------|------|
| 只有PHOENIX_DIR | ❌ FAIL | phoenix.py遮蔽包 |
| 只有HERMES_HOME | ✅ OK | phoenix/被识别为包 |
| PHOENIX_DIR在前 | ❌ FAIL | 同上 |
| HERMES_HOME在前 | ✅ OK（首次） | 但PHOENIX_DIR在前时后续导入可能失败 |

### 受影响的功能

修复前，以下功能静默失败（try/except吃掉错误）：
1. `session persist` — on_session_finalize中记忆持久化
2. `diary write` — 会话日记写入
3. `self_wiring_kg` — 知识图谱更新
4. `phoenix_memory` — 记忆自动提取

## safe_json_writer 原子写入

### 架构

```
extern/safe_json_writer.py
├── SafeJsonWriter类
│   ├── atomic_write() — tempfile→fsync→os.replace
│   └── file_lock — fcntl.flock(LOCK_EX/LOCK_UN)
├── _patched_write_text() — 替换Path.write_text
│   └── 只拦截phoenix/data/目录下的.json文件
├── _patched_open() — 替换builtins.open
│   └── 只拦截phoenix/data/目录下的.json文件+"w"模式
└── install_patches() / is_patched()
```

### 关键设计决策（DeepSeek v4-pro 4轮审查）

1. **双层拦截**（write_text + open）：Phoenix内部有的用write_text有的用open("w")，双层确保全覆盖
2. **范围限定**：只拦截`path_str.startswith(str(DATA_DIR))`的.json文件，不影响其他路径
3. **不替换方法**：不替换Phoenix类的方法（会丢失副作用），而是拦截底层IO
4. **不调用asdict**：保留原序列化逻辑，不假设数据是dataclass
5. **Lock文件0字节**：fcntl.flock在进程退出时自动释放，lock文件可安全删除

### 覆盖的写入点（15个）

| 文件 | 写入方式 | 数据文件 |
|------|---------|---------|
| core/state.py | write_text | state.json |
| self_heal/evolution.py | write_text | evolution.json |
| self_heal/antibody.py | write_text | antibodies.json |
| self_heal/unified_maintenance.py | write_text | diary/extracted/ltm/antibodies |
| self_heal/improvement_patterns.py | write_text | improvement_patterns.json |
| self_heal/skill_crystallizer.py | write_text | skill_crystals.json |
| security/token_tracker.py | write_text | token_tracker.json |
| security/crypto_layer.py | write_text | 加密存储 |
| router/subagent_model_router.py | write_text | 路由配置 |
| workflow/engine.py | write_text | 工作流状态 |
| auto_save.py | write_text | 自动保存检查点 |
| phoenix_mcp_server.py | write_text | MCP Server数据 |

### 压力测试结果

- 20线程×5文件并发写入：20/20 ✅
- 30线程同文件并发写入：30/30 ✅
- 15线程×3文件×5轮端到端：75/75 ✅
- 3进程跨进程写入（之前session测试）：60/60 ✅

### 安装时机

补丁在phoenix-full插件的`_get_phoenix()`中调用`install_patches()`，
不是在模块导入时（避免import-time副作用）。

## 其他修复记录

- `StateManager` → `AppStateManager`：phoenix-full插件L334的类名修正
  （core/state.py中实际类名是AppStateManager，原插件用了不存在的StateManager）
