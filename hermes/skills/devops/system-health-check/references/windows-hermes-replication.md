# Windows Hermes / Claude Code 复刻迁移架构

## 背景

将 Linux 端（192.168.0.194）的 Hermes + Claude Code + 鲁班系统完整复刻到 Windows 端（192.168.0.107），并适配 Windows 系统特性。

### 目标节点架构

```
鲁班一号 (Linux Claude Code)  ──── Linux端 ──── 192.168.0.194
    │
鲁班二号 (Windows Claude Code) ──── Windows端 ── 192.168.0.107
    │
Hermes三号 (Windows Hermes)  ──── Windows端 ── 192.168.0.107
    │
DeepSeek (方案论证)          ──── API调用 ─── 无状态
```

### Windows Hermes 根目录

`D:\Users\Administrator\HermesRPG\hermes-windows\`

### Windows Claude Code 根目录

`C:\Users\Administrator\.claude\`

---

## 当前差距分析（2026-05-12）

### Linux 端 vs Windows 端对比

| 组件 | Linux端 (`~/.hermes/`) | Windows端 (`D:\HermesRPG\hermes-windows\`) | 差距 |
|------|------------------------|------------------------------------------|------|
| hermes-agent 核心 | ✅ 完整 | ✅ 存在 | OK |
| **Plugins** | course-correct/phoenix_full/task-tree-sync/upgrade-guard | ❌ 全部缺失 | **严重** |
| **luban MCP Server** | `~/.hermes/luban/mcp_server.py` (423行) | ❌ 未部署 | **严重** |
| **Skills** | 38个 + luban skill | ⚠️ `skills/`目录存在但内容未同步 | **需同步** |
| **MCP Servers** | doudian-rpa + win-tools | ⚠️ win-tools存在但未注册到config | **需配置** |
| Claude Code Hooks | model-lock-guard.sh 等3个 | ✅ 已有 | OK |
| xunfei-proxy | ✅ 运行中 18721 | ✅ 已部署 | OK |
| RTK | ✅ 已配置 | ✅ 已配置 | OK |
| AGENTS.md | ✅ 完整 | ⚠️ 存在但可能未同步关键规则 | 需对比 |

### 关键发现

1. **Windows Hermes `.hermes` 目录几乎为空**：`D:\Users\Administrator\HermesRPG\hermes-windows\.hermes\` 只含 `hooks/` 和 `skills/` 两个子目录，config.yaml 等核心文件不在此处
2. **Windows Hermes config.yaml 实际位置**：`D:\Users\Administrator\HermesRPG\hermes-windows\config.yaml`（不在 `.hermes/` 子目录）
3. **Windows Claude Code settings.json 已配置**：`ANTHROPIC_BASE_URL=http://192.168.0.194:18721`（指向Linux xunfei-proxy），hooks 已配置

---

## 复刻任务清单（8项）

| ID | 优先级 | 任务 | 状态 | 说明 |
|----|--------|------|------|------|
| W1 | 🔴 高 | Hermes Plugins 同步 | 待做 | course-correct/phoenix_full/task-tree-sync/upgrade-guard |
| W2 | 🔴 高 | Skills 目录同步 | 待做 | 38个skills + luban skill |
| W3 | 🔴 高 | luban MCP Server 部署 | 待做 | mcp_server.py + config.yaml 注册 |
| W4 | 🟠 中 | MCP Servers 同步 | 待做 | doudian-rpa + win-tools 注册 |
| W5 | 🟢 低 | Claude Code Hooks 对比 | 已OK | 跳过 |
| W6 | 🟠 中 | AGENTS.md 等配置同步 | 待做 | CLAUDE.md/SOUL.md 等关键文件 |
| W7 | 🟠 中 | Hermes 启动验证 | 待做 | hermes.bat 启动 + 完整性检查 |
| W8 | 🟢 低 | 对比测试 | 待做 | Windows vs Linux 能力验证 |

### W1: Hermes Plugins 同步

**源路径（Linux）**：`~/.hermes/hermes-agent/plugins/`
- `course-correct/` — 代码文件拦截硬路由
- `phoenix_full/` — Phoenix 路由插件
- `task-tree-sync/` — 任务树同步
- `upgrade-guard/` — 升级守卫

**目标路径（Windows）**：`D:\Users\Administrator\HermesRPG\hermes-windows\plugins\`

**验证命令**：
```bash
# Linux端检查源
ls -la ~/.hermes/hermes-agent/plugins/course-correct/
ls -la ~/.hermes/hermes-agent/plugins/phoenix_full/
ls -la ~/.hermes/hermes-agent/plugins/task-tree-sync/
ls -la ~/.hermes/hermes-agent/plugins/upgrade-guard/

# Windows端检查目标
ssh Administrator@192.168.0.107 "dir D:\Users\Administrator\HermesRPG\hermes-windows\plugins\"
```

### W2: Skills 目录同步

**源路径（Linux）**：`~/.hermes/skills/`（38个分类 + luban）

**目标路径（Windows）**：`D:\Users\Administrator\HermesRPG\hermes-windows\skills\`

**已知 Windows 已有 skills**：
- autonomous-ai-agents, creative, data-science, devops, diagramming, dogfood, domain, email, gaming, gifs, github, media, mcp, mlops, note-taking, productivity, red-teaming, research, smart-home, social-media, yuanbao

**缺失**：ai/, apple/, core/, leisure/, superpowers-zh/ 等

### W3: luban MCP Server 部署

**源文件（Linux）**：
- `~/.hermes/luban/mcp_server.py` — luban MCP Server 主文件

**部署步骤**：
1. 复制 `mcp_server.py` 到 Windows：`D:\Users\Administrator\HermesRPG\hermes-windows\luban\`
2. 在 `config.yaml` 的 `mcp_servers:` 下注册 luban 条目
3. 重启 Hermes Gateway 使配置生效
4. 验证 MCP 加载：`ssh ... "hermes mcp list"`

### W6: AGENTS.md 配置同步

**关键配置文件**（Linux → Windows）：
- `~/.hermes/CLAUDE.md` — Hermes 本地修改规则
- `~/.hermes/HERMES.md` — Hermes 系统说明
- `~/.hermes/SOUL.md` — 灵魂配置
- `~/.hermes/AGENTS.md` — 代理规则（需从 `~/.hermes/hermes-agent/AGENTS.md` 同步）

**验证**：
```bash
# 对比关键配置的 md5
md5sum ~/.hermes/CLAUDE.md
ssh Administrator@192.168.0.107 "certutil -hashfile D:\Users\Administrator\HermesRPG\hermes-windows\AGENTS.md MD5"
```

---

## 已验证可用的 Windows 配置

### xunfei-proxy 已部署
- 监听端口：18721
- 启动脚本：`D:\Users\Administrator\HermesRPG\hermes-windows\start-xunfei-proxy.bat`

### Claude Code settings.json
```json
{
  "env": {
    "ANTHROPIC_AUTH_TOKEN": "cfe46d1764d812685df99001b70a2d7a:NDhkY2UxMWI2OGIwNTRiNWQyYWVhMTdl",
    "ANTHROPIC_BASE_URL": "http://192.168.0.194:18721",
    "ANTHROPIC_MODEL": "astron-code-latest",
    "ANTHROPIC_SMALL_FAST_MODEL": "MiniMax-M2.7-highspeed"
  },
  "hooks": {
    "PreToolUse": [
      { "matcher": "Edit|Write", "hooks": [{ "type": "command", "command": "C:/Git/usr/bin/bash.exe C:/Users/Administrator/.hermes/hooks/model-lock-guard.sh" }] },
      { "matcher": "Bash", "hooks": [{ "type": "command", "command": "C:/Git/usr/bin/bash.exe C:/Users/Administrator/.hermes/hooks/unified-bash-guard.sh" }] }
    ],
    "Stop": [{ "hooks": [{ "type": "command", "command": "C:/Git/usr/bin/bash.exe C:/Users/Administrator/.hermes/hooks/luban-stop-hook.sh", "timeout": 30 }] }],
    "SessionEnd": [{ "hooks": [{ "type": "command", "command": "C:/Git/usr/bin/bash.exe C:/Users/Administrator/.hermes/hooks/luban-stop-hook.sh", "timeout": 30 }] }]
  }
}
```

---

## 参考命令

### 检查 Windows Hermes 结构
```bash
ssh Administrator@192.168.0.107 "powershell -Command 'Get-ChildItem D:\Users\Administrator\HermesRPG\hermes-windows\.hermes -ErrorAction SilentlyContinue | Select-Object Name'"
ssh Administrator@192.168.0.107 "powershell -Command 'Get-ChildItem D:\Users\Administrator\HermesRPG\hermes-windows\plugins -ErrorAction SilentlyContinue | Select-Object Name'"
```

### 检查 Windows Claude Code 配置
```bash
ssh Administrator@192.168.0.107 'powershell -Command "Get-Content C:\Users\Administrator\.claude\settings.json"'
```

### 传输文件到 Windows（tar + SCP + Python 解压）
```bash
# 1. Linux 端打包
tar czf /tmp/hermes-plugins.tar.gz -C ~/.hermes/hermes-agent/plugins course-correct phoenix_full task-tree-sync upgrade-guard

# 2. SCP 到 Windows
scp /tmp/hermes-plugins.tar.gz Administrator@192.168.0.107:C:/temp/hermes-plugins.tar.gz

# 3. Windows 端解压（写 Python 脚本执行，避免 PowerShell 转义问题）
cat > /tmp/sync_extract.py << 'PYEOF'
import tarfile
from pathlib import Path
with tarfile.open(r"C:\temp\hermes-plugins.tar.gz", "r:gz") as tf:
    tf.extractall(Path(r"D:\Users\Administrator\HermesRPG\hermes-windows\plugins"))
PYEOF
scp /tmp/sync_extract.py Administrator@192.168.0.107:C:/temp/sync_extract.py
ssh Administrator@192.168.0.107 "python C:\\temp\\sync_extract.py"
```
