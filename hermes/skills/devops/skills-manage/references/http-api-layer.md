# HTTP API 层架构

## 问题
skills-manage 是 Tauri 应用，前端通过 `window.__TAURI_INTERNALS__.invoke()` 调用 Rust 后端。
但 `pnpm dev` 启动的 Vite dev server（端口24200）没有 Tauri 后端，浏览器访问看不到数据。

## 解决方案：Flask HTTP API + 前端路由

### 架构图
```
浏览器 → Vite(24200) → invoke() → tauri.ts路由判断
                                          ├─ Tauri环境 → window.__TAURI_INTERNALS__.invoke()
                                          └─ 非Tauri → fetch(http://localhost:24202/api/...)
                                                              ↓
                                                        Flask API(24202) → SQLite
```

### 修改的文件

1. **`api_server.py`**（新建）— Flask HTTP API，读取 SQLite，暴露 REST 端点
2. **`src/lib/tauri.ts`** — 新增 `httpInvoke()` 函数，`isTauriRuntime()` 为 false 时自动路由
3. **所有 store 文件** — 移除 `isTauriRuntime()` 分支和 fixture 数据，统一走 `invoke()`
4. **`src/lib/explanationStream.ts`** — 移除 `isTauriRuntime` 引用

### tauri.ts 核心逻辑

```typescript
const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:24202/api";

function isTauriRuntime(): boolean {
  return !!(window as any).__TAURI_INTERNALS__;
}

// 统一invoke入口：Tauri环境走IPC，浏览器走HTTP
export async function invoke<T>(cmd: string, args?: Record<string, unknown>): Promise<T> {
  if (isTauriRuntime()) {
    return tauriInvoke(cmd, args);
  }
  return httpInvoke<T>(cmd, args);
}

// HTTP API调用：将Tauri command名映射到REST端点
async function httpInvoke<T>(cmd: string, args?: Record<string, unknown>): Promise<T> {
  const url = commandToUrl(cmd, args);
  const response = await fetch(url);
  if (!response.ok) throw new Error(`API error: ${response.status}`);
  return response.json();
}
```

### command → URL 映射

| Tauri Command | HTTP Method | URL |
|---------------|-------------|-----|
| get_agents | GET | /api/agents |
| scan_all_skills | GET | /api/scan-all |
| get_skills_by_agent | GET | /api/skills/{agent_id} |
| get_central_skills | GET | /api/central/skills |
| get_central_skill_bundles | GET | /api/central/bundles |
| get_skill_detail | GET | /api/skill/{skill_id}/detail |
| read_file_by_path | GET | /api/file?path=... |
| get_setting | GET | /api/settings/{key} |
| set_setting | PUT | /api/settings/{key} |

### SQLite Schema 陷阱

`skill_installations` 表实际列：
- skill_id, agent_id, installed_path, link_type, symlink_target, created_at

**不存在的列**（不要在SQL中引用）：
- ❌ `install_method`
- ❌ `is_read_only`

### 防火墙配置

1号Linux双层防火墙，两个都要加：
```bash
# iptables PORT_GUARD链（在REJECT规则之前插入）
sudo iptables -I PORT_GUARD <行号> -p tcp --dport 24200 -j ACCEPT
sudo iptables -I PORT_GUARD <行号> -p tcp --dport 24202 -j ACCEPT

# nftables inet port_guard
sudo nft add rule inet port_guard input tcp dport 24200 accept
sudo nft add rule inet port_guard input tcp dport 24202 accept
```

### CORS 配置

api_server.py 使用 flask-cors：
```python
CORS(app, origins=["http://localhost:24200", "http://192.168.0.194:24200"])
```

### 启动命令

```bash
# 1. 启动API服务器（后台）
cd /mnt/hdd/projects/skills-manage && python3 -u api_server.py --port 24202 &

# 2. 启动Vite前端
cd /mnt/hdd/projects/skills-manage && VITE_API_BASE=http://localhost:24202/api pnpm dev --host 0.0.0.0 --port 24200
```

### ⚠️ VITE_API_BASE 跨机器访问（关键陷阱！）

从Windows浏览器访问Linux端24200时，前端JS默认调 `http://localhost:24202/api` — 但localhost在Windows上指向Windows自己，不是Linux！所有API调用都会connection refused。

**修复**：在项目根目录创建 `.env` 文件（Vite自动加载）：
```
VITE_API_BASE=http://192.168.0.194:24202/api
```

**验证**：重启Vite后，检查编译后的代码是否包含正确地址：
```bash
curl -s http://192.168.0.194:24200/src/lib/tauri.ts | grep "VITE_API_BASE"
# 应看到: "VITE_API_BASE": "http://192.168.0.194:24202/api"
```

**注意**：`.env` 修改后必须重启Vite dev server才生效（`sudo systemctl restart skills-manage-web`）。

### 验证

```bash
# API健康检查
curl http://127.0.0.1:24202/api/health

# 测试数据
curl http://127.0.0.1:24202/api/agents | python3 -c "import json,sys; d=json.load(sys.stdin); print(f'{len(d)} agents')"
curl http://127.0.0.1:24202/api/skills/hermes | python3 -c "import json,sys; d=json.load(sys.stdin); print(f'{len(d)} skills')"
```

### 已知限制

1. **写操作未实现** — API目前只支持读操作，安装/卸载技能仍需Tauri应用
2. **事件推送不支持** — Tauri的event系统（如explanationStream）在浏览器端无法工作
3. **Vite HMR端口冲突** — vite.config.ts中HMR默认用24201，需改为24203避免与旧API端口冲突
4. **TS类型错误** — `@tauri-apps/api/event` 的 UnlistenFn 等类型在非Tauri环境报TS2307，不影响运行

### 数据库还原后API需重启

删除db.sqlite让Tauri重建后，API服务器（Flask）需要重启才能读取新数据库：
```bash
# 杀掉旧API进程，重启
pkill -f "api_server.py"
cd /mnt/hdd/projects/skills-manage && python3 -u api_server.py --port 24202 &
```

### VNC桌面Chrome CDP启动

在VNC桌面启动Chrome验证前端时，SingletonLock会阻止9222端口监听：
```bash
# 必须清理锁文件或用临时profile
pkill -9 chrome
rm -f ~/.config/google-chrome/SingletonLock
DISPLAY=:1 google-chrome --remote-debugging-port=9222 --user-data-dir=/tmp/chrome-debug-profile --no-first-run "http://192.168.0.194:24200"
# 验证
curl -s http://127.0.0.1:9222/json/version
```
