---
name: settings
description: Claude Code/CodePilot settings.json 配置指南 - Hooks 自动化、环境变量、权限管理
type: config
---

# SETTINGS - 配置指南

## settings.json 结构

```json
{
  "hooks": {
    "PreToolUse": [...],
    "PostToolUse": [...],
    "UserPromptSubmit": [...],
    "Stop": [...]
  },
  "environment": {
    "HTTP_PROXY": "...",
    "HTTPS_PROXY": "..."
  },
  "enableAllProjectMcpServers": true,
  "enabledMcpjsonServers": ["jira", "github", "slack"]
}
```

## Hook 事件

| 事件 | 触发时机 | 用途 |
|------|----------|------|
| `PreToolUse` | 工具执行前 | 阻止危险操作（如修改 main 分支） |
| `PostToolUse` | 工具执行后 | 自动格式化、运行测试、同步文件 |
| `UserPromptSubmit` | 用户提交提示时 | 添加上下文、建议技能 |
| `Stop` | Agent 停止时 | 决定是否继续、清理临时文件 |

## Hook 响应格式

```json
{
  "block": false,
  "message": "可选的反馈信息",
  "suppressOutput": false,
  "continue": true
}
```

### 字段说明
| 字段 | 类型 | 说明 |
|------|------|------|
| `block` | boolean | 是否阻止操作（仅 PreToolUse） |
| `message` | string | 反馈信息，会显示给用户 |
| `suppressOutput` | boolean | 是否隐藏命令输出 |
| `continue` | boolean | 是否继续（Stop 事件） |

## Hook 示例

### 示例 1: 阻止在 main 分支编辑
```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          {
            "type": "command",
            "command": "[ \"$(git branch --show-current)\" != \"main\" ] || { echo '{\"block\": true, \"message\": \"不能在 main 分支编辑文件\"}' >&2; exit 2; }",
            "timeout": 5
          }
        ]
      }
    ]
  }
}
```

### 示例 2: 编辑后自动格式化 Python 代码
```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Edit|Write",
        "matchExtension": ".py$",
        "hooks": [
          {
            "type": "command",
            "command": "black --quiet \"$CLAUDE_FILE_PATH\"",
            "timeout": 10
          }
        ]
      }
    ]
  }
}
```

### 示例 3: 提交前自动记录记忆
```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash\\(git commit",
        "hooks": [
          {
            "type": "command",
            "command": "~/.claude/memory_bridge.sh remember \"git commit: $CLAUDE_USER_PROMPT\"",
            "timeout": 5
          }
        ]
      }
    ]
  }
}
```

### 示例 4: 提交时添加上下文
```json
{
  "hooks": {
    "UserPromptSubmit": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "git log --oneline -5",
            "timeout": 5,
            "injectContext": "recent_commits"
          }
        ]
      }
    ]
  }
}
```

## 环境变量

### Python 脚本环境
```json
{
  "environment": {
    "PYTHONPATH": "/path/to/python",
    "PYTHONUNBUFFERED": "1"
  }
}
```

### 网络代理环境
```json
{
  "environment": {
    "HTTP_PROXY": "http://127.0.0.1:7890",
    "HTTPS_PROXY": "http://127.0.0.1:7890",
    "NO_PROXY": "localhost,127.0.0.1,192.168.0.0.0.0/8"
  }
}
```

### OpenClaw/Hermes 特定环境
```json
{
  "environment": {
    "OPENCLAW_HOME": "/home/simon/openclaw",
    "HERMES_TELEGRAM_DISABLE_FALLBACK_IPS": "true",
    "HERMES_LOG_LEVEL": "DEBUG"
  }
}
```

## MCP 服务器配置

### JIRA 集成
```json
{
  "mcpServers": {
    "jira": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "@anthropic/mcp-jira"],
      "env": {
        "JIRA_HOST": "${JIRA_HOST}",
        "JIRA_EMAIL": "${JIRA_EMAIL}",
        "JIRA_API_TOKEN": "${JIRA_API_TOKEN}"
      }
    }
  }
}
```

### GitHub 集成
```json
{
  "mcpServers": {
    "github": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "@anthropic/mcp-github"],
      "env": {
        "GITHUB_TOKEN": "${GITHUB_TOKEN}"
      }
    }
  }
}
```

### Telegram 集成
```json
{
  "mcpServers": {
    "telegram": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "@anthropic/mcp-telegram"],
      "env": {
        "TELEGRAM_BOT_TOKEN": "${TELEGRAM_BOT_TOKEN}"
      }
    }
  }
}
```

## Linux 环境变量设置

### 永久设置（添加到 ~/.bashrc）
```bash
# 编辑 ~/.bashrc
nano ~/.bashrc

# 添加以下内容
export HTTP_PROXY="http://127.0.0.1:7890"
export HTTPS_PROXY="http://127.0.0.1:7890"
export OPENCLAW_HOME="/home/simon/openclaw"
export HERMES_LOG_LEVEL="INFO"

# 应用更改
source ~/.bashrc
```

### systemd 服务环境变量
```ini
# /etc/systemd/user/hermes-gateway.service
[Service]
Environment="HTTP_PROXY=http://127.0.0.1:7890"
Environment="HTTPS_PROXY=http://127.0.0.1:7890"
ExecStart=/home/simon/.hermes/hermes-agent/scripts/hermes-gateway
```

## Windows 环境变量设置

### 系统环境变量
```powershell
# PowerShell 设置
[Environment]::SetEnvironmentVariable("HTTP_PROXY", "http://127.0.0.1:7890", "User")
[Environment]::SetEnvironmentVariable("HTTPS_PROXY", "http://127.0.0.1:7890", "User")

# 重启终端生效
```

### 临时设置（当前会话）
```cmd
# CMD 设置
set HTTP_PROXY=http://127.0.0.1:7890
set HTTPS_PROXY=http://127.0.0.1:7890

# PowerShell 设置
$env:HTTP_PROXY = "http://127.0.0.1:7890"
$env:HTTPS_PROXY = "http://127.0.0.1:7890"
```

## 退出码含义

| 退出码 | 含义 | 影响 |
|--------|------|------|
| 0 | 成功 | 继续执行 |
| 1 | 非阻塞错误 | 继续执行，显示错误 |
| 2 | 阻塞错误 | 停止执行（仅 PreToolUse） |
| 其他 | 错误 | 继续执行，显示错误 |

## 常见配置场景

### 场景 1: RPA 开发环境
```json
{
  "environment": {
    "PYTHONUNBUFFERED": "1",
    "DISPLAY": ":99"
  },
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Write",
        "matchExtension": ".py$",
        "hooks": [
          {
            "type": "command",
            "command": "black \"$CLAUDE_FILE_PATH\" && pylint \"$CLAUDE_FILE_PATH\"",
            "timeout": 15
          }
        ]
      }
    ]
  }
}
```

### 场景 2: 服务器运维
```json
{
  "environment": {
    "SSH_TIMEOUT": "30",
    "SSH_KEY": "~/.ssh/id_rsa"
  },
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash\\(ssh",
        "hooks": [
          {
            "type": "command",
            "command": "echo \"SSH 连接目标: $CLAUDE_COMMAND_ARGS\"",
            "timeout": 2
          }
        ]
      }
    ]
  }
}
```

### 场景 3: Hermes Agent 管理
```json
{
  "environment": {
    "HTTP_PROXY": "http://127.0.0.1:7890",
    "HTTPS_PROXY": "http://127.0.0.1:7890",
    "NO_PROXY": "localhost,127.0.0.1"
  },
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Write",
        "matchExtension": "(py|yaml)$",
        "matchPath": ".hermes/",
        "hooks": [
          {
            "type": "command",
            "command": "hermes config reload || true",
            "timeout": 10
          }
        ]
      }
    ]
  }
}
```

## 配置文件位置

| 平台 | 全局配置 | 项目配置 |
|------|----------|----------|
| Windows | `%USERPROFILE%\.claude\settings.json` | `项目\.claude\settings.json` |
| Linux | `~/.claude/settings.json` | `项目/.claude/settings.json` |
| CodePilot | `~/.codepilot/settings.json` | `项目/.codepilot/settings.json` |

## 相关文档

- `SOUL.md` - Buddy 人格设定
- `STYLE.md` - 写作风格指南
- `SKILL_RPA.md` - RPA 自动化技能
- `technical_rules.md` - RPA 硬性规则
