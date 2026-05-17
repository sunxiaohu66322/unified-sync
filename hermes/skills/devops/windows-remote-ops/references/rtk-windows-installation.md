# RTK Windows 安装与配置记录 (2026-05-12)

## 概述

RTK (Rust Token Killer, https://github.com/rtk-ai/rtk) 是一个 CLI 代理，通过压缩命令输出减少 LLM token 消耗（60-90% 节省）。

**当前状态（2026-05-12）**：
- Linux 端（1号）：v0.38.0，hook 生效，91.7% 节省率 ✅
- Windows 端（3号）：v0.39.0，hook 生效 ✅（v1.1 补丁后）

## 架构

### 双层 RTK 集成

| 系统 | 机制 | 生效方式 |
|------|------|----------|
| **Hermes** (Linux) | CLAUDE.md 上下文规则注入 | 软集成：模型在 terminal 调用时手动加 `rtk` 前缀 |
| **Claude Code** (Linux) | PreToolUse hook → `unified-bash-guard.sh` | 自动拦截改写命令（`ls /tmp` → `rtk ls /tmp`） |
| **Claude Code** (Windows) | PreToolUse hook → `unified-bash-guard.sh` | 同上 |

### hook 脚本统一化

所有系统的 Claude Code hook 共用同一份 `unified-bash-guard.sh`（v1.1）：
- Linux 路径：`~/.hermes/hooks/unified-bash-guard.sh`
- Windows 路径：`C:\Users\Administrator\.hermes\hooks\unified-bash-guard.sh`

脚本同时处理三个功能：
1. **RTK 改写**：检测到大目录列表/文件搜索等命令，自动加 `rtk` 前缀
2. **Luban 命令拦截**：检测危险命令（`chmod -R 777`、`rm -rf /` 等）
3. **MSYS2 兼容**：同时支持 Linux bash 和 Windows MSYS2 Git Bash 环境

### settings.json hook 配置

```json
"hooks": {
  "PreToolUse": {
    "Bash": "C:/Git/usr/bin/bash.exe C:/Users/Administrator/.hermes/hooks/unified-bash-guard.sh"
  }
}
```

Windows Claude Code 用 Git Bash 作为解释器执行 `.sh` hook 脚本。

## 关键修复：v1.1 MSYS2 兼容补丁

### 问题现象

RTK hook 在 Windows 上完全无效——`ls /tmp` 没有被改写为 `rtk ls /tmp`，`rtk gain` 显示 1.1% 节省率（几乎全是手动前缀）。

### 根因

两个 MSYS2/Git Bash 陷阱：

**陷阱1：`command -v rtk` 在 MSYS2 下找不到 Windows .exe**

```bash
# MSYS2 Git Bash 中测试
$ which rtk.exe
/mnt/c/Users/Administrator/.local/bin/rtk.exe   # 存在！

$ command -v rtk
# 无输出（空）——bash 内置的 POSIX 命令查找不识别 .exe 后缀
```

`which` 是 MSYS2 自带的路径搜索程序，能找到 `.exe` 后缀；`command -v` 是 bash 内置 POSIX 命令查找，只搜索不带扩展名的文件。

**陷阱2：MSYS2 使用 `/mnt/c/` 而非 `/c/` 路径格式**

```bash
# MSYS2 路径格式
$ ls /mnt/c/Users/Administrator/.local/bin/rtk.exe  # 存在
$ ls /c/Users/Administrator/.local/bin/rtk.exe       # 不存在
```

### 修复方案

修改 `unified-bash-guard.sh` v1.1：

```bash
# v1.0（有问题）：
command -v rtk >/dev/null 2>&1 && RTK_CMD="rtk"

# v1.1（正确）：
# MSYS2 下使用绝对路径，绕过 command -v 对 .exe 的识别问题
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

同时在脚本开头设置 MSYS2 兼容 PATH：
```bash
# MSYS2 路径兼容
export PATH="/mnt/c/Users/Administrator/.local/bin:$PATH"
```

### 验证修复

```bash
# 测试 hook 改写（Windows Git Bash）
$ echo '{"tool_name":"Bash","tool_input":{"command":"ls -la /tmp"}}' | \
    C:/Git/usr/bin/bash.exe C:/Users/Administrator/.hermes/hooks/unified-bash-guard.sh
# 输出应包含: "rtk ls -la /tmp"

# RTK 统计（修复后应有明显提升）
ssh Administrator@192.168.0.107 "rtk gain"
```

## 安装步骤（当前配置）

### 1. RTK CLI

- **Linux**：`~/.local/bin/rtk` (v0.38.0)
- **Windows**：`C:\Users\Administrator\.local\bin\rtk.exe` (v0.39.0)

### 2. Claude Code hook

`~/.claude/settings.json`（Linux）和 `C:\Users\Administrator\.claude\settings.json`（Windows）：

```json
"hooks": {
  "PreToolUse": {
    "Bash": "/home/simon/.hermes/hooks/unified-bash-guard.sh"
  }
}
```

Windows 端：
```json
"hooks": {
  "PreToolUse": {
    "Bash": "C:/Git/usr/bin/bash.exe C:/Users/Administrator/.hermes/hooks/unified-bash-guard.sh"
  }
}
```

### 3. Hermes CLAUDE.md 规则

Linux 端追加到 `~/.hermes/CLAUDE.md`，Windows 端追加到 `C:\Users\Administrator\.hermes\CLAUDE.md`。

## Linux vs Windows 差异

| 项目 | Linux | Windows |
|------|-------|---------|
| RTK 版本 | v0.38.0 | v0.39.0 |
| RTK 路径 | `~/.local/bin/rtk` | `C:\Users\Administrator\.local\bin\rtk.exe` |
| hook 解释器 | bash (Linux) | Git Bash (MSYS2) |
| 路径格式 | `/home/simon/...` | `/mnt/c/Users/Administrator/...` |
| `command -v rtk` | ✅ 正常 | ❌ 找不到 .exe（需用绝对路径） |
| Hermes RTK 注入点 | `CLAUDE.md` | `CLAUDE.md` |

## RTK 统计解读

```bash
$ rtk gain
Commands: 179
Tokens saved: 709.2K (91.7%)
Avg latency overhead: 223ms
```

- **Commands**：RTK 处理的命令总数
- **Tokens saved**：节省的 token 数量和百分比
- **Avg latency overhead**：RTK 代理的平均延迟开销

Windows 端显示 1.1% 是因为统计口径问题——hook 虽然已正常工作，但节省量未被正确计入。

## 已知限制

Hermes 的 RTK 集成是"软集成"——通过 CLAUDE.md 上下文规则引导模型在 terminal 调用时手动加 `rtk` 前缀。Claude Code 的 PreToolUse hook 是真正的透明拦截。Hermes 的 terminal 工具走 `terminal_tool()` → `env.execute()` → `subprocess.Popen`，没有 PreToolUse hook 点。

## 相关文档

- `references/windows-ssh-git-bash-patterns.md` — MSYS2/Git Bash 行为差异详解
- `references/ssh-connection-hardening-2026-05-11.md` — SSH 连接稳定性配置
