# safe_json_writer.py 实际接口

`safe_json_writer.py`位置：`~/.hermes/phoenix/extern/safe_json_writer.py`

## 导出成员（`dir()`结果）

```
['_AtomicWriteWrapper', '_PHOENIX_DATA_DIR', '_atomic_write', 
 '_is_phoenix_data_path', '_original_open', '_original_write_text',
 '_patched_open', '_patched_write_text', '_patches_installed',
 '_thread_lock', 'builtins', 'fcntl', 'install_patches', 
 'is_patched', 'json', 'os', 'safe_read_json', 'safe_write_json', 
 'sys', 'tempfile', 'threading']
```

**没有`SafeJsonWriter`类**。

## 核心API

### `install_patches()`
安装monkey-patch，使`Path.write_text()`和`open()`对Phoenix data目录自动原子化。无返回值，失败抛异常。

### `is_patched() -> bool`
检查patch是否已安装。

### `safe_write_json(path: str, data: dict)` ⚠️ 参数是dict，不是字符串！

原子写入。**`data`是原始dict对象**，函数内部会做`json.dumps()`。

```python
# ✅ 正确：传dict
safe_write_json(str(path), data)

# ❌ 错误：传字符串会导致双重序列化！
safe_write_json(str(path), json.dumps(data))  # 文件变成转义字符串
```

**双重序列化后果**：`json.loads(file_content)` 返回str而非dict。
**修复**：`json.loads(json.loads(file_content))` 二次解析恢复。

### `safe_read_json(path: str, default=None)`
原子读取。返回dict或`default`。

## 内部机制

1. `fcntl.flock` 跨进程锁（`.lock`文件）
2. `threading.Lock` 同进程锁
3. `tempfile` + `os.replace()` 原子替换
4. `fsync()` 刷盘

## 使用示例（从memory-steward）

```python
sys.path.insert(0, str(Path.home() / ".hermes/phoenix"))
from extern.safe_json_writer import install_patches, is_patched, safe_write_json

if not is_patched():
    install_patches()

safe_write_json(str(path), data)  # 传dict，不传字符串！
```

## 降级策略

如果导入失败（Phoenix extern不存在），回退到普通写：
```python
content = json.dumps(data, ensure_ascii=False, indent=2)
path.parent.mkdir(parents=True, exist_ok=True)
with open(path, "w", encoding="utf-8") as f:
    f.write(content)
```
