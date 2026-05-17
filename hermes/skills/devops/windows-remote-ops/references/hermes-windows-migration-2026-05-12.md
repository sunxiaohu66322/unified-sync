# Hermes Windows 复刻任务记录（2026-05-12）

## 任务目标

将 Linux 端 Hermes 系统完整迁移到 Windows（192.168.0.107），包括：
- hermes-agent（主脑）
- Claude Code（代码执行）
- 鲁班系统（luban-guard）
- MCP 服务（win-tools / doudian-rpa）

## 迁移成果

| 组件 | Windows 目标路径 | 状态 |
|------|-----------------|------|
| hermes-agent 核心 | `C:\HermesRPG\hermes-windows\` | ✅ 完成 |
| hermes venv | `C:\HermesRPG\hermes-windows\venv\` | ✅ 完成 |
| Claude Code | `C:\HermesRPG\claude-windows\` | ✅ 完成 |
| 鲁班 | `C:\HermesRPG\luban-windows\` | ✅ 完成 |
| MCP servers | `C:\HermesRPG\mcp-servers\` | ✅ 完成 |
| hermes.bat | `C:\HermesRPG\hermes.bat` | ✅ 完成 |
| claude.bat | `C:\HermesRPG\claude.bat` | ✅ 完成 |
| luban.bat | `C:\HermesRPG\luban.bat` | ✅ 完成 |
| hermes 配置 | `C:\Users\Administrator\.hermes\` | ⚠️ .env 完成，config.yaml 未传 |
| Claude Code mcp.json | `C:\Users\Administrator\.claude\mcp.json` | ✅ 完成 |

## 关键路径约定

```
SFTP 根目录           = C:\Users\Administrator\           （SSH OpenSSH for Windows）
hermes 配置主目录      = C:\Users\Administrator\.hermes\  （不是 D:\）
Claude Code mcp.json  = C:\Users\Administrator\.claude\mcp.json
hermes.bat 路径       = C:\HermesRPG\hermes.bat
项目主目录            = D:\HermesRPG\（实际）= C:\HermesRPG\（SFTP别名）
```

**重要**：SFTP 的根目录是 `C:\Users\Administrator\`，不是 `/`。所以 `scp file.py Administrator@192.168.0.107:file.py` 会传到 `C:\Users\Administrator\file.py`。

## 标准迁移流程

### Step 1: 打包（Linux 端）

```bash
# 打包 hermes-agent（排除 venv/node_modules/logs）
tar czf /tmp/hermes-agent-core.tar.gz \
  --exclude='**/venv' --exclude='**/node_modules' --exclude='**/logs' \
  hermes-agent/

# 打包 Claude Code（排除 cache/node_modules）
tar czf /tmp/claude-core.tar.gz \
  --exclude='**/cache' --exclude='**/node_modules' \
  claude/

# 打包鲁班（全部）
tar czf /tmp/luban-core.tar.gz luban/
```

### Step 2: SCP 上传到 Windows 临时目录

```bash
scp /tmp/hermes-agent-core.tar.gz Administrator@192.168.0.107:C:/temp/
scp /tmp/claude-core.tar.gz Administrator@192.168.0.107:C:/temp/
scp /tmp/luban-core.tar.gz Administrator@192.168.0.107:C:/temp/
```

### Step 3: Python 解压到目标目录

```python
import tarfile, shutil
from pathlib import Path

def extract_to(src, dest):
    with tarfile.open(src, 'r:gz') as tf:
        tf.extractall(Path(dest))
    print(f'Extracted: {src} -> {dest}')

extract_to(r'C:\temp\hermes-agent-core.tar.gz', r'D:\HermesRPG')
extract_to(r'C:\temp\claude-core.tar.gz', r'D:\HermesRPG')
extract_to(r'C:\temp\luban-core.tar.gz', r'D:\HermesRPG')
```

### Step 4: 创建 venv + 安装依赖

```python
import subprocess, sys

def setup_venv(venv_path, core_path):
    # 创建 venv
    subprocess.run([sys.executable, '-m', 'venv', venv_path], check=True)
    pip = Path(venv_path) / 'Scripts' / 'pip.exe'
    
    # 安装核心依赖
    subprocess.run([str(pip), 'install', '--upgrade', 'pip'], check=True)
    subprocess.run([str(pip), 'install', '-e', core_path], check=True)
    
    # 关键：手动安装 pyproject.toml 遗漏的运行时依赖
    subprocess.run([str(pip), 'install', 'filelock'], check=True)
    
    print(f'Venv ready: {venv_path}')

setup_venv(r'D:\HermesRPG\hermes-windows\venv', r'D:\HermesRPG\hermes-windows')
```

### Step 5: 写入 BAT 启动脚本

```python
import base64

scripts = {
    'hermes.bat': f'''@echo off
set HERMES_HOME=C:\\Users\\Administrator\\.hermes
set PATH=%HERMES_HOME%;%PATH%
call "%~dp0hermes-windows\\venv\\Scripts\\python.exe" -m hermes_agent.cli %*''',
    'claude.bat': f'''@echo off
call "%~dp0claude-windows\\venv\\Scripts\\python.exe" -m claude %*''',
    'luban.bat': f'''@echo off
set LUBAN_DIR=%~dp0luban-windows
call "%~dp0luban-windows\\venv\\Scripts\\python.exe" "%LUBAN_DIR%\\luban.py" %*''',
}

for name, content in scripts.items():
    b64 = base64.b64encode(content.encode()).decode()
    # 通过 SSH + PowerShell 写入
    print(f'Write {name}: {len(content)} bytes')
```

### Step 6: 迁移 MCP 配置

```python
# Windows Claude Code mcp.json 位置
WIN_CLAUDE_MCP = r'C:\Users\Administrator\.claude\mcp.json'

mcp_config = {
    "mcpServers": {
        "hermes": {"command": "hermes", "env": {}},
        "github": {"command": "npx", "args": ["@modelcontextprotocol/server-github"]},
        "MiniMax": {...},
        "firecrawl": {...},
        "win-tools": {
            "command": "python",
            "args": ["-X", "utf8", "C:/HermesRPG/mcp-servers/win-tools/server.py"],
            "env": {}
        },
        "doudian-rpa": {
            "command": "python",
            "args": ["-X", "utf8", "C:/HermesRPG/mcp-servers/doudian-rpa/server.py"],
            "env": {}
        }
    }
}
```

## 关键踩坑

### 1. filelock 运行时缺失

**症状**：`hermes --version` 报错 `ModuleNotFoundError: No module named 'filelock'`

**根因**：hermes-agent 的 `pyproject.toml` 依赖列表中没有 `filelock`，但运行时 `hermes_agent/sessions/session_store.py` 需要它。

**修复**：手动 `pip install filelock`

**验证**：
```bash
hermes --version  # 应输出版本号
```

### 2. SCP 无法直接写 D:\ 路径

**症状**：`scp file.py Administrator@192.168.0.107:D:/path/file.py` 报 "No such file or directory"

**根因**：SCP 的 Windows 路径解析问题，D 盘非用户主目录

**正确做法**：先 SCP 到用户主目录，再用 Python `shutil.move` 移动

### 3. BAT 文件中的路径转义

**错误**：`%~dp0hermes-windows\venv\...` — 反斜杠在 BAT 中可能被解析

**正确**：统一用正斜杠 `/`，BAT 中 `call "%~dp0hermes-windows/venv/Scripts/python.exe"` 可以正常工作

### 4. MCP mcp.json 在 Windows 的正确位置

**错误**：`C:\Users\Administrator\.hermes\mcp.json`（Linux 路径习惯）

**正确**：`C:\Users\Administrator\.claude\mcp.json`（Claude Code 的配置目录）

### 5. config.yaml 未传输

**状态**：SCP 路径格式问题未解决，待用 SFTP `put` 命令处理

## 验证命令

```bash
# hermes 版本
hermes --version

# Claude Code 版本
claude --version

# 鲁班健康检查
luban health

# MCP 列表（如果 hermes 在运行）
hermes mcp list

# BAT 文件存在性
dir C:\HermesRPG\*.bat
```

## 已知未完成项

1. **config.yaml** — Linux `~/.hermes/config.yaml` 未传输到 `C:\Users\Administrator\.hermes\config.yaml`
2. **win-tools / doudian-rpa 依赖** — pywinauto 等 Windows 专有依赖未安装验证
3. **鲁班功能测试** — 只验证了 `luban --help`，未实际运行代码任务
4. **skills 目录** — Linux 的 skills 目录（~600MB）未迁移
