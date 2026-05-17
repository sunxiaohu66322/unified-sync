---
name: TaskTreeBoard Autostart
description: Windows本地任务看板系统(V5)的位置、启动方式、自启动配置和AI智能体
type: project
originSessionId: d1ebed51-a14a-4f14-999e-88c42786beb1
---

## 任务树看板系统 (V5)

- **项目路径**: `G:\Users\Administrator\task-tree-board\`
- **启动命令**: `C:\Python311\python.exe board_server.py 8899`
- **访问地址**: `http://192.168.0.107:8899/`
- **技术栈**: Python Flask + SQLite + MiniMax AI + TickTick API

### V5 新功能
1. **个人任务管理** — 添加/编辑/删除个人任务和日程
2. **AI 碎片整理** — 输入碎片想法，MiniMax AI 自动整理成结构化任务
3. **对话扫描** — 自动扫描 Claude Code / Hermes 对话，AI 提取任务
4. **TickTick 同步** — 任务推送到 TickTick，手机端可见
5. **AI 守护进程** — 后台自动扫描对话提取任务

### 文件清单
| 文件 | 用途 |
|------|------|
| `board_server.py` | Flask 主服务 |
| `board_index.html` | 前端页面 |
| `ai_agent.py` | MiniMax AI 碎片整理智能体 |
| `conversation_scanner.py` | 增量对话扫描器 |
| `ticktick_sync.py` | TickTick Open API v1 对接 |
| `agent_daemon.py` | AI 守护进程（后台自动扫描） |

### 自启动配置
1. **开机自启**: Windows计划任务 `TaskTreeBoard`，ONSTART 触发，VBS 隐藏窗口
2. **崩溃守护**: Windows计划任务 `TaskTreeBoardWatchdog`，每1分钟检查8899端口
3. **AI 守护进程**: Windows计划任务 `TaskTreeBoardAgent`，ONSTART 触发
4. **启动脚本**: `start_autostart.bat` → `start_hidden.vbs`
5. **守护脚本**: `watchdog.bat`
6. **AI 守护脚本**: `start_agent.bat` → `start_agent_hidden.vbs`
7. **日志**: `taskboard.log`、`watchdog.log`、`agent_daemon.log`

### TickTick 配置
- OAuth Token: `~/.ticktick_tokens.json`
- Client ID: `5ZHfx2V62haDL3zYVS`
- 项目: 任务看板(6650d0f8e4b0f5e9d1e0c5d2), Shopping List, 习惯追踪

### 版本区别
- **Linux 194节点**: V1 版本，`task-board.service`，端口8899
- **Windows 107本机**: V5 版本，AI+TickTick+对话扫描，端口8899

### Why: 任务看板需要AI自动提取任务+TickTick同步，V4只做对话任务整理
### How to apply: 如果8899不通，先检查本机进程，再检查计划任务；TickTick不同步检查 ~/.ticktick_tokens.json 是否过期
