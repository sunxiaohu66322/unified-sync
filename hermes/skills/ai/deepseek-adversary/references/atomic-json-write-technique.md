# Phoenix JSON并发写入原子化方案 — 完整记录

## 任务背景

**问题**：Phoenix系统多进程（Phoenix主进程、MCP Server进程、phoenix_full插件进程）同时写入同一JSON文件，无协调机制导致：
- JSON半写状态（文件损坏）
- 记忆数据丢失
- bridge读取残缺数据崩溃

**涉及文件**：
- `~/.hermes/phoenix/core/state.py` — `AppStateManager._save_state()`
- `~/.hermes/phoenix/self_heal/evolution.py` — `EvolutionEngine._save()`
- `~/.hermes/phoenix/phoenix_mcp_server.py` — `MCP Server._write_json()`

## GitHub方案搜集结果

| 来源 | 方案 | 关键点 |
|------|------|--------|
| Hermes bug #12684 | fcntl.flock() | JSONL并发写损坏修复 |
| Claude Code #29050 | 原子rename + 杀毒软件阻断fallback | 高频写入+非原子fallback导致损坏 |
| Python官方讨论 | atomicwrites废弃，推荐os.replace() | 标准库已足够 |
| Stack Overflow共识 | tempfile + os.rename() | 原子写入标准模式 |
| autorun项目 | FileLock + RLock + tempfile+rename | 双层锁 |
| ClawTeam项目 | cross-platform file locking + atomic writes | 跨平台 |

## 审查过程（4轮）

### v1 设计方案 → 发现2个🔴

**方案**：整体方法替换 + SafeJsonWriter
**漏洞**：
1. Monkey-patch替换整个方法 → 丢失脏标记清除、回调等副作用
2. asdict()序列化假设 → 若_state非dataclass则TypeError
3. safe_read_json缺return
4. MCP Server修改非永续

### v2 实现方案 → 发现3个🟠

**修复**：改用Path.write_text拦截，不替换方法
**新漏洞**：
1. _atomic_write_text缺少fcntl/tempfile/os导入 → NameError崩溃
2. 前缀检查用`startswith("data")` → `data_other`误匹配
3. 直接open()绕过补丁 → 原子性保证有盲区

### v3 最终实现 → 通过 ✅

**修复**：双层拦截（Path.write_text + builtins.open）+ 严格Path.is_relative_to()检查 + _AtomicWriteWrapper
**结果**：零🔴漏洞

## 最终实现架构

```
~/.hermes/phoenix/extern/safe_json_writer.py
    ├── _PHOENIX_DATA_DIR = ~/.hermes/phoenix/data
    ├── _is_phoenix_data_path()     # Path.is_relative_to() 严格检查
    ├── _atomic_write()             # 核心：fcntl.flock + tempfile + os.replace
    ├── _patched_write_text()       # Path.write_text monkey-patch
    ├── _patched_open()             # builtins.open monkey-patch
    ├── _AtomicWriteWrapper         # 文件包装器，close时原子替换
    ├── install_patches()           # 安装所有monkey-patch
    └── uninstall_patches()         # 紧急回滚

集成点：
plugins/phoenix_full/__init__.py
    └── _get_phoenix() → install_patches()

phoenix_mcp_server.py
    └── _write_json() → path.write_text() (利用已patch的write_text)
```

## 关键设计决策

| 决策 | 选择 | 原因 |
|------|------|------|
| 拦截层次 | 底层write操作 | 不替换方法，保留所有副作用 |
| 路径检查 | Path.is_relative_to() | 严格前缀匹配，防`data_other`误匹配 |
| 覆盖范围 | Path.write_text + builtins.open | 双重拦截，覆盖所有写入路径 |
| 并发控制 | fcntl.flock + threading.Lock | 跨进程+同进程线程安全 |
| 原子替换 | os.replace() | ext4上原子目录项操作 |

## 验证测试

| 测试 | 规模 | 结果 |
|------|------|------|
| 单线程基本写入 | 1 thread | ✅ |
| 多线程并发写入 | 5 threads × 10 iters | ✅ 无错误，文件完整 |
| 多进程并发写入 | 3 processes × 20 iters | ✅ 无错误，文件完整 |
| Phoenix完整加载 | Phoenix V5.1启动 | ✅ patch自动安装 |
| MCP Server写入 | write_text() | ✅ 正常 |
| 非Phoenix路径隔离 | 外部文件写入 | ✅ 不受影响 |

## 审查发现的关键漏洞模式

### 1. 整体方法替换陷阱
**问题**：直接替换`_save_state`等方法会丢失方法内部的副作用逻辑（脏标记、回调、日志）
**正确做法**：拦截底层操作，保留方法逻辑完整

### 2. 序列化假设陷阱
**问题**：假设`asdict()`或特定序列化方式适用于所有数据结构
**正确做法**：不碰序列化逻辑，让原始方法处理

### 3. 前缀检查粒度陷阱
**问题**：`startswith("data")`会错误匹配`data_other`
**正确做法**：使用`Path.is_relative_to()`或添加路径分隔符

### 4. 单层拦截不完整陷阱
**问题**：只拦截`Path.write_text`，`open("w")`仍直写
**正确做法**：同时拦截`builtins.open`，用wrapper缓冲写入

## 部署后监控点

1. **锁文件残留**：`.lock`文件会累积，但无害（0字节）
2. **临时文件残留**：极端情况下`.phoenix_tmp_*`可能残留
3. **性能影响**：fcntl.flock阻塞写，但Phoenix写入频率低，影响可忽略
