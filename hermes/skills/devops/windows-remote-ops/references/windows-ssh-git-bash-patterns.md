# MSYS2 / Git Bash 关键行为差异

本文档记录从实际调试中发现的 MSYS2（Git Bash for Windows）与标准 Linux Bash 的关键差异。这些差异直接影响 shell hook 脚本在 Windows Git Bash 环境下的行为。

## 1. 路径格式：/mnt/c/ vs /c/

**MSYS2 使用 `/mnt/c/` 格式**，而非 Windows CMD 的 `C:\` 格式：

| 环境 | 路径格式 | 示例 |
|------|----------|------|
| Windows CMD | `C:\Users\...` 或 `C:/Users/...` | `C:\Users\Administrator` |
| MSYS2 Git Bash | `/mnt/c/Users/...` | `/mnt/c/Users/Administrator` |
| Git Bash (旧版/精简) | `/c/Users/...` | `/c/Users/Administrator` |

**影响**：Linux 上写的 shell 脚本若使用 `/c/` 路径，在 MSYS2 下会报"不存在"。

**当前系统状态**（2026-05-12）：
- 3号Windows 的 Git Bash 使用 `/mnt/c/` 格式（新版 MSYS2）
- hook 脚本 `unified-bash-guard.sh` 已配置 MSYS2 兼容 PATH：`PATH="/mnt/c/Users/Administrator/.local/bin:$PATH"`

**验证方法**：
```bash
# 在 3号 Windows Git Bash 中测试
$ ls /mnt/c/Users/Administrator/.local/bin/rtk.exe
/mnt/c/Users/Administrator/.local/bin/rtk.exe

$ ls /c/Users/Administrator/.local/bin/rtk.exe
ls: /c/Users/...: No such file or directory
```

## 2. `command -v` 不识别 Windows .exe 可执行文件

**核心问题**：MSYS2 的 `command -v`（bash 内置）对 Windows `.exe` 文件返回空，即使文件存在且可执行。

```bash
# Windows Git Bash 中测试
$ which rtk.exe
/mnt/c/Users/Administrator/.local/bin/rtk.exe

$ command -v rtk
# 无输出（空），但 which 能找到！

$ command -v rtk.exe
# 同样无输出
```

**根因**：`which` 是 MSYS2 自带的路径搜索程序，能找到 `.exe` 后缀；`command -v` 是 bash 内置的 POSIX 命令查找，只搜索 `$PATH` 中不带扩展名的文件。

**影响范围**：任何依赖 `command -v <cmd>` 来检测 Windows 可执行文件的 shell hook 脚本都会失败。

**修复方案**：使用绝对路径替代 `command -v` 检测：

```bash
# ❌ 错误：在 MSYS2 下找不到 Windows .exe
RTK_CMD=$(command -v rtk)

# ✅ 正确：显式遍历可能路径
for rtk_exe in \
    "/mnt/c/Users/Administrator/.local/bin/rtk.exe" \
    "/c/Users/Administrator/.local/bin/rtk.exe" \
    "$LOCALAPPDATA/rtk.exe" \
    "rtk.exe"
do
    if [ -x "$rtk_exe" ]; then
        RTK_CMD="$rtk_exe"
        break
    fi
done
```

**当前系统已修复**：`unified-bash-guard.sh` v1.1 已改用绝对路径调用 rtk。

## 3. 路径变量扩展：~ 在 MSYS2 下的行为

MSYS2 会自动将 `~` 扩展为 MSYS2 风格的路径（通常是 `/c/Users/<user>`），这与纯 Windows 路径不兼容。

**受影响场景**：如果 hook 脚本使用 `~/...` 路径，然后在 MSYS2 下执行，可能导致路径解析失败。

**当前系统状态**：所有脚本已改用绝对路径，不依赖 `~` 扩展。

## 4. 环境变量大小写

**关键差异**：MSYS2 会自动同步 Windows 环境变量，但某些变量的命名可能存在大小写差异。

| Windows | MSYS2 | 示例 |
|---------|--------|------|
| `USERNAME` | `USERNAME` | Administrator |
| `USERPROFILE` | `USERPROFILE` | C:\Users\Administrator |
| `LOCALAPPDATA` | `LOCALAPPDATA` | C:\Users\Administrator\AppData\Local |

**注意**：`$LOCALAPPDATA` 在 hook 脚本中可直接使用（MSYS2 会正确解析）。

## 5. subprocess 管道中的 Python 调用

从 bash 通过管道调用 Python 执行 Windows 命令时，**stdout 会被 bash 管道吞噬**（尤其是在 Windows SSH 服务器场景）：

```bash
# ❌ 错误：输出被管道吞噬，看不到结果
ssh Administrator@192.168.0.107 "python -c \"print('hello')\""

# ✅ 正确：使用 -u (unbuffered) 或重定向到文件
ssh ... "python -u -c \"print('hello')\""
ssh ... "python -c \"import sys; sys.stdout.reconfigure(encoding='utf-8'); print('hello')\""
```

**可靠模式**：写 Python 脚本到临时文件 → SCP 上传 → 执行 → 读输出文件。

详见 `windows-remote-ops` SKILL.md 章节：**"SSH中执行Python的stdout被吞"**。

## 6. Git Bash 作为解释器时的特殊行为

当 `settings.json` 中的 hook 配置使用 Git Bash 作为解释器时：

```json
"hooks": {
  "PreToolUse": {
    "Bash": "C:/Git/usr/bin/bash.exe C:/Users/Administrator/.hermes/hooks/unified-bash-guard.sh"
  }
}
```

**行为特点**：
- Git Bash 负责加载并执行 `.sh` 脚本
- 脚本内的 `echo`/`read` 等命令在 Git Bash 环境下运行
- STDIN 接收来自 Claude Code 的 JSON（hookSpecificOutput 格式）
- STDOUT 输出修改后的 JSON

**关键**：脚本必须是 **MSYS2 兼容**的，不能依赖 Linux 特有的 `/proc`、`/dev` 等路径。

## 7. RTK hook 调试技巧

当 RTK hook 行为异常时，按以下顺序排查：

### 步骤1：确认 MSYS2 路径格式
```bash
# 在 Windows Git Bash 中
pwd          # 确认是 /mnt/c/... 格式
ls /mnt/c/Users/Administrator/.local/bin/rtk.exe
```

### 步骤2：确认 rtk 可执行
```bash
# 绝对路径测试
/mnt/c/Users/Administrator/.local/bin/rtk.exe ls
/mnt/c/Users/Administrator/.local/bin/rtk.exe gain
```

### 步骤3：测试 hook 脚本
```bash
# 直接调用 hook，传入测试 JSON
echo '{"tool_name":"Bash","tool_input":{"command":"ls /tmp"}}' | bash -c '.../unified-bash-guard.sh'
```

### 步骤4：检查 Claude Code 日志
如果 hook 未生效，检查 Claude Code 的 `.claude/logs/` 中的错误信息。

## 相关文档

- `references/rtk-windows-installation.md` — RTK v0.39.0 在 Windows 的安装和配置
- `references/ssh-connection-hardening-2026-05-11.md` — SSH 连接稳定性配置
- `references/winrm-debugging-2026-05-11.md` — WinRM 调试记录
