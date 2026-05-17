# delegate_task subF 根因诊断（2026-05-09/10）

## 现象

`delegate_task`子agent报错 `API call failed after 3 retries`，request dump显示：
- URL: `https://maas-coding-api.cn-huabei-1.xf-yun.com/v2/chat/completions`（讯飞端点，非MiniMax）
- Authorization: `Bearer None`（api_key为空）

## 根因链条（两层）

### 根因1: resolve_runtime_provider返回${MINIMAX_API_KEY}字面量

**位置**: `hermes_cli/runtime_provider.py` 的 `resolve_runtime_provider()` 函数

**问题**: config.yaml中`providers.minimax.api_key: ${MINIMAX_API_KEY}`，`_expand_env_vars()`在load_config时用`os.environ.get()`展开。但`resolve_runtime_provider()`在某些代码路径下直接读取原始config值而非展开后的值，返回字面量`${MINIMAX_API_KEY}`（18字符）而非125字符的实际key。

**修复**: 在`delegate_tool.py`第2318行添加`os.path.expandvars()`:
```python
effective_api_key = os.path.expandvars(resolved.get("api_key", ""))
```

**注意**: 此修复写入文件后，需要重启CLI进程才能生效。运行中的进程不会热加载delegate_tool.py的修改。

### 根因2: 子agent的base_url被auxiliary_client重写

**位置**: `hermes_cli/auxiliary_client.py`

**问题**: 当`provider=minimax`时，`_get_named_custom_provider("minimax")`返回None（因为minimax不是custom provider），fallback到auth.py的ProviderConfig（国际版minimax.io URL），然后auxiliary_client重写URL为讯飞端点。

**修复**: config.yaml中用`provider: custom:minimax`而非`provider: minimax`:
```yaml
delegation:
  model: MiniMax-M2.7-highspeed
  provider: custom:minimax  # 不是 minimax
```

`_get_named_custom_provider("custom:minimax")`能正确返回config.yaml中providers.minimax的api_key和base_url。

## 诊断方法

### 检查resolve_runtime_provider返回值
```python
from hermes_cli.runtime_provider import resolve_runtime_provider
result = resolve_runtime_provider("custom:minimax")
print(f"api_key length: {len(result.get('api_key', ''))}")  # 应为125，不是18
print(f"base_url: {result.get('base_url', '')}")  # 应为minimaxi.com
```

### 检查request dump
```bash
ls -lt ~/.hermes/sessions/request_dump_* | head -3
# 查看最新dump的URL和Authorization header
```

### 检查gateway进程环境变量
```bash
# 找到hermes主进程PID
ps aux | grep hermes_cli | grep -v grep
# 检查是否有MINIMAX_API_KEY
cat /proc/<PID>/environ | tr '\0' '\n' | grep MINIMAX
```

## 关键发现

1. **gateway进程os.environ中没有MINIMAX_API_KEY** — .env通过load_hermes_dotenv在Python启动时加载，但shell环境变量不设置
2. **AUXILIARY_APPROVAL_API_KEY存在于gateway环境** — auxiliary client展开${MINIMAX_API_KEY}后设置了此变量
3. **config.py的_expand_env_vars使用os.environ.get()** — 如果gateway进程的os.environ中没有MINIMAX_API_KEY，展开结果为空字符串
4. **delegate_tool.py的patch不热加载** — 需要重启CLI进程

## 验证状态

- ✅ 并行双鲁班分身验证通过（修复provider=custom:minimax后）
- ⚠️ expandvars修复已写入文件但未重启CLI验证
- ⚠️ 完整的delegate_task→子agent→鲁班MCP链路尚未端到端验证
