# Hermes插件跨节点部署指南

## 核心发现（2026-05-11）

**Windows Hermes缺`course-correct`和`task-tree-sync`插件**，导致鲁班硬路由完全失效。

**根因**：插件代码在 `~/.hermes/hermes-agent/plugins/`（安装目录），但部署时从未同步到 `~/.hermes/plugins/`（运行目录）。

## 插件位置结构

```
~/.hermes/hermes-agent/plugins/    ← 源代码（需要从这里复制）
    ├── course-correct/
    ├── task-tree-sync/
    ├── phoenix_full/
    └── ...

~/.hermes/plugins/                 ← 运行目录（Hermes实际加载这里）
    ├── phoenix-full/              ← Windows有
    ├── course-correct/            ← Windows缺
    └── task-tree-sync/            ← Windows缺
```

**关键规则**：更新Linux端插件后，必须手动同步到Windows端。Hermes不自动同步。

## 同步步骤

### 1. 检查缺失

```bash
# Linux端
ls ~/.hermes/hermes-agent/plugins/

# Windows端
ssh Administrator@192.168.0.107 "dir /ad /b C:\Users\Administrator\.hermes\plugins"
```

### 2. 拉取到本地

```bash
rsync -avz simon@192.168.0.194:/home/simon/.hermes/hermes-agent/plugins/course-correct/ /tmp/plugins/course-correct/
rsync -avz simon@192.168.0.194:/home/simon/.hermes/hermes-agent/plugins/task-tree-sync/ /tmp/plugins/task-tree-sync/
```

### 3. 用base64传输到Windows（SCP对长路径静默失败）

```python
import base64, os

def transfer_plugin_file(src_file, dst_dir):
    fname = os.path.basename(src_file)
    with open(src_file, "rb") as f:
        data = base64.b64encode(f.read()).decode()
    with open(f"/tmp/{fname}.b64", "w") as f:
        f.write(data)
    os.system(f"scp /tmp/{fname}.b64 Administrator@192.168.0.107:C:/Users/Administrator/{fname}.b64")
    os.system(f'ssh Administrator@192.168.0.107 "certutil -f -decode C:/Users/Administrator/{fname}.b64 \\"{dst_dir}\\\\{fname}\\""')
    os.remove(f"/tmp/{fname}.b64")
```

### 4. 创建Windows目录（用PowerShell，不用cmd mkdir）

```bash
ssh Administrator@192.168.0.107 "powershell -Command \"New-Item -ItemType Directory -Force -Path C:\\Users\\Administrator\\.hermes\\plugins\\course-correct\\\""
```

**踩坑**：`mkdir` 命令在Windows SSH中会把已存在的文件名的路径当成文件而非目录。PowerShell的 `New-Item -ItemType Directory` 更可靠。

### 5. 更新config.yaml

```yaml
# ~/.hermes/config.yaml
plugins:
  enabled:
  - course-correct      # 新增
  - disk-cleanup
  - phoenix-full
  - task-tree-sync     # 新增
```

### 6. 重启Hermes

Windows Hermes不是服务，需要手动重启：

```bash
ssh Administrator@192.168.0.107 "taskkill /F /IM python.exe 2>nul; start /B hermes.bat"
```

## 验证

```bash
# 检查插件是否被加载
hermes mcp serve --help 2>&1 | grep -i course
```

## Windows SSH特殊限制

- `$_` 变量被bash解析，PowerShell命令必须写成脚本文件执行
- `findstr` 在Git Bash中不存在，用 `grep` 或PowerShell `Select-String`
- SCP对某些路径失效，base64+certutil是可靠传输方案
- WSL bash (`C:\WINDOWS\system32\bash.exe`) 不认Windows路径，用Git Bash (`C:\Git\usr\bin\bash.exe`)
