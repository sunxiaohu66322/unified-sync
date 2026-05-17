---
name: Hermes3-to-Hermes1 Migration Plan
description: Hermes 3 资产迁移到 Hermes 1 + Hermes 3 降级为工具节点 + 双机备份方案
type: project
originSessionId: abf30bd6-1dd3-464c-8b1b-9d725e64a50f
---
# Hermes 3 → Hermes 1 迁移 + 降级方案

## 一、需要迁移到 Hermes 1 的核心资产

### A. 必须迁移（Hermes 1 没有，Hermes 3 独有）

| # | 资产 | 路径 (Hermes 3) | 目标路径 (Hermes 1) | 说明 |
|---|------|-----------------|---------------------|------|
| 1 | **DeepSeek 对弈技能** | `.hermes/skills/ai/deepseek-adversary/` | `/home/simon/.hermes/skills/ai/deepseek-adversary/` | 核心价值技能，含提示词模板 |
| 2 | **AI 对弈协作技能** | `.hermes/skills/autonomous-ai-agents/adversarial-ai-collaboration/` | `/home/simon/.hermes/skills/autonomous-ai-agents/adversarial-ai-collaboration/` | 通用对弈框架 |
| 3 | **DeepSeek API Key** | `.hermes/.env` 中的 `DEEPSEEK_API_KEY` | `/home/simon/.hermes/.env` | 迁移密钥 |
| 4 | **DeepSeek 对弈脚本** | `G:\Users\Administrator\Desktop\deepseek_adversary.py` | `/home/simon/.hermes/scripts/deepseek_adversary.py` | Python 对弈脚本 |
| 5 | **Hermes-鲁班协作技能** | `.hermes/skills/hermes-luban-collaboration/` | `/home/simon/.hermes/skills/hermes-luban-collaboration/` | Hermes→Claude Code 委派 |
| 6 | **电子朝廷技能** | `.hermes/skills/electronic-court/` | `/home/simon/.hermes/skills/electronic-court/` | 多Agent协作：叔大→孔明→鲁班 |
| 7 | **记忆文件** | `.hermes/memories/MEMORY.md` + `USER.md` | `/home/simon/.hermes/memories/` | 合并到 Hermes 1 记忆 |
| 8 | **IDENTITY.md** | `.hermes/IDENTITY.md` | 合并到 Hermes 1 的 IDENTITY.md | 身份定义 |
| 9 | **模型路由配置** | `.hermes/phoenix/config/subagent_routing.json` | 合并到 Hermes 1 Phoenix 配置 | DeepSeek 路由条目 |
| 10 | **context_length_cache.yaml** | `.hermes/context_length_cache.yaml` | `/home/simon/.hermes/context_length_cache.yaml` | 模型上下文窗口目录 |
| 11 | **models_dev_cache.json** | `.hermes/models_dev_cache.json` | `/home/simon/.hermes/models_dev_cache.json` | 模型元数据缓存 |

### B. 建议迁移（提升 Hermes 1 能力）

| # | 资产 | 说明 |
|---|------|------|
| 12 | MiniMax MCP 技能组 | `.hermes/skills/ai/minimax-*` (6个) — 图片/音乐/视频/TTS 生成 |
| 13 | ComfyUI 技能 | `.hermes/skills/creative/comfyui/` — V5 图片/视频/音频生成 |
| 14 | 创意技能组 | `.hermes/skills/creative/` (17个) — 设计/图表/动画 |
| 15 | 研究技能组 | `.hermes/skills/research/` (7个) — arxiv/firecrawl/tavily |
| 16 | MLOps 技能组 | `.hermes/skills/mlops/` (15个) — 训练/推理/评估 |

### C. 不需要迁移

| 类别 | 原因 |
|------|------|
| Windows 调试技能 (port-manager, hdd-health 等) | 服务器是 Linux，不适用 |
| Phoenix V4.8 本体 | Hermes 1 已有自己的 Phoenix Open，更稳定 |
| Windows 启动脚本 (.bat/.vbs) | 不适用 |
| hermes_daemon.py / hermes_init.py | Hermes 1 有自己的 systemd 服务 |
| Windows 工具修复 (browser_tool 等) | 不适用 |

---

## 二、DeepSeek 对弈技能 — Claude Code 能否直接用？

**结论：能，但需要适配。**

### 当前技能的工作方式
- Hermes Agent 通过 `terminal` 工具执行 Python 脚本调用 DeepSeek API
- 使用 `openai` 库，OpenAI 兼容格式
- API Key 硬编码在 SKILL.md 中：`sk-c50990bd4d7a451bb3505e32d7d1ee66`
- 端点：`https://api.deepseek.com`

### Claude Code 使用方式
Claude Code 没有内置的 "terminal 执行 Python" 概念，但有 Bash 工具，效果等价。两种用法：

**用法 1：直接 Bash 调用（推荐）**
```bash
python -c "
from openai import OpenAI
client = OpenAI(api_key='sk-c50990...', base_url='https://api.deepseek.com')
resp = client.chat.completions.create(
    model='deepseek-v4-pro',
    messages=[{'role':'user','content':'攻击以下方案...'}],
    temperature=0.7, max_tokens=8192
)
print(resp.choices[0].message.content)
"
```

**用法 2：把脚本放到 Hermes 1 服务器，SSH 调用**
```bash
ssh simon@192.168.0.194 "python3 ~/.hermes/scripts/deepseek_adversary.py --task '需求' --max-rounds 5"
```

**用法 3：内联对弈（零依赖降级方案）**
- 不调 API，Claude 自己切换视角模拟攻击
- SKILL.md 里已有完整提示词模板，直接照做
- 优势：零成本零延迟；劣势：缺少真正外部视角

### 迁移到 Hermes 1 后
Hermes 1 的 Hermes Agent 可以直接用 terminal 调用，比 Windows 端更稳定（Linux 无 GBK 问题）。

---

## 三、Hermes 3 降级为工具节点方案

### 降级后的角色定义

| 能力 | 降级前 (Hermes 3) | 降级后 (工具节点) |
|------|-------------------|-------------------|
| Hermes Gateway | 本地运行 8642 | **停止**，改用 Hermes 1 的 API |
| Phoenix | 本地运行（有 bug） | **停止**，改用 Hermes 1 的 Phoenix Daemon |
| 记忆系统 | 本地 memories/ | **统一到 Hermes 1**，本地只做缓存 |
| 技能系统 | 本地 skills/ | **核心技能迁到 Hermes 1**，本地保留工具类 |
| WebUI | 本地 8650 | **改为代理 Hermes 1 的 WebUI** |
| Claude Code | 本地运行 | **保留**，这是核心工具能力 |
| MCP 服务器 | 本地运行 | **保留**，这是工具层 |
| 浏览器操作 | 本地 Chrome | **保留**，这是 Windows 独有能力 |

### 降级后保留什么（工具层）

1. **Claude Code CLI** — 本地代码编辑、文件操作
2. **MCP 服务器**：
   - `playwright` — 浏览器自动化
   - `chrome-devtools` — Chrome DevTools
   - `MiniMax` — 图片理解 + 搜索
   - `firecrawl` — 网页抓取
   - `mcpbrowser` — 浏览器操作
3. **本地脚本** — PowerShell/Bat 工具脚本
4. **rsync 接收端** — 从 Hermes 1 接收备份

### 降级后删除什么

1. Hermes Gateway 进程和服务
2. Phoenix Daemon 进程
3. `.hermes/skills/` 中已迁移到 Hermes 1 的技能
4. `.hermes/plugins/phoenix_full/`
5. `.hermes/hermes_daemon.py`, `hermes_init.py`
6. `.hermes/start_all_services.bat` 等启动脚本

### 降级后新增什么

1. **Hermes 1 API 代理配置** — Claude Code 的 settings.json 指向 Hermes 1
2. **SSH 快捷命令** — 快速调用 Hermes 1 的 Phoenix API
3. **备份接收脚本** — 自动接收 Hermes 1 的存档推送

---

## 四、双机备份方案

### 架构

```
Hermes 1 (192.168.0.194)                    Hermes 3 (192.168.0.107)
┌─────────────────────┐                     ┌──────────────────────┐
│  存档系统 (已有)      │                     │  备份存储             │
│  /home/simon/.hermes/│── rsync ──────────→ │  D:\hermes_backup\   │
│  archives/           │   每5分钟            │    daily/            │
│                     │                     │    weekly/           │
│  新增: 备份推送脚本   │── rsync ──────────→ │    full/             │
│  backup_to_win.sh    │   每次存档后         │                      │
└─────────────────────┘                     └──────────────────────┘
```

### 备份内容

| 类别 | 路径 (Hermes 1) | 频率 | 说明 |
|------|-----------------|------|------|
| 存档 | `/home/simon/.hermes/archives/` | 已有定时 | 现有存档系统 |
| 记忆 | `/home/simon/.hermes/memories/` | 每次更新 | 核心记忆 |
| 技能 | `/home/simon/.hermes/skills/` | 变更时 | 含迁移过来的技能 |
| Phoenix 数据 | `/home/simon/.hermes/phoenix/data/` | 每小时 | facts/sessions |
| 配置 | `/home/simon/.hermes/config.yaml`, `.env` | 变更时 | 配置快照 |
| IDENTITY | `/home/simon/.hermes/IDENTITY.md` | 变更时 | 身份定义 |
| 模型缓存 | `/home/simon/.hermes/models_dev_cache.json` | 变更时 | 模型元数据 |
| 脚本 | `/home/simon/.hermes/scripts/` | 变更时 | 含对弈脚本 |

### 实现方式

**在 Hermes 1 上新增一个脚本** `backup_to_win.sh`：

```bash
#!/bin/bash
# Hermes 1 → Windows 备份推送
# 在现有存档脚本执行后自动触发

WIN_HOST="Administrator@192.168.0.107"
WIN_BACKUP_DIR="/d/hermes_backup"

# 增量同步核心资产
rsync -avz --delete \
  /home/simon/.hermes/memories/ \
  ${WIN_HOST}:${WIN_BACKUP_DIR}/memories/

rsync -avz --delete \
  /home/simon/.hermes/skills/ \
  ${WIN_HOST}:${WIN_BACKUP_DIR}/skills/

rsync -avz \
  /home/simon/.hermes/phoenix/data/ \
  ${WIN_HOST}:${WIN_BACKUP_DIR}/phoenix_data/

rsync -avz \
  /home/simon/.hermes/config.yaml \
  /home/simon/.hermes/.env \
  /home/simon/.hermes/IDENTITY.md \
  /home/simon/.hermes/models_dev_cache.json \
  ${WIN_HOST}:${WIN_BACKUP_DIR}/config/

# 存档同步（只同步最近7天）
rsync -avz --modify-window=604800 \
  /home/simon/.hermes/archives/ \
  ${WIN_HOST}:${WIN_BACKUP_DIR}/archives/
```

**挂载到 crontab**：
```cron
# 现有存档后推送备份
0 */6 * * * /home/simon/.hermes/scripts/backup_to_win.sh >> /tmp/backup_to_win.log 2>&1
```

### Windows 端恢复流程

如果 Hermes 1 服务器挂了：
1. `D:\hermes_backup\` 有最近的所有数据
2. 在 Windows 上临时启动 Hermes Gateway 指向备份数据
3. 或者直接用 Claude Code + 备份中的技能文件继续工作

---

## 五、操作分工

### A. Hermes 1 上操作（需要 SSH 到服务器执行）

| # | 操作 | 命令/方式 | 前置条件 |
|---|------|-----------|---------|
| 1 | 创建技能目录 | `mkdir -p ~/.hermes/skills/ai/deepseek-adversary/` 等 | SSH 连接 |
| 2 | 复制技能文件 | 从 Windows rsync/scp 到服务器 | SSH 连接 |
| 3 | 合并 .env 中的 DEEPSEEK_API_KEY | 编辑 `/home/simon/.hermes/.env` | SSH 连接 |
| 4 | 合并记忆文件 | 编辑 `/home/simon/.hermes/memories/MEMORY.md` | SSH 连接 |
| 5 | 合并 subagent_routing.json | 编辑 Phoenix 路由配置 | SSH 连接 |
| 6 | 创建 backup_to_win.sh | 写入脚本，添加 crontab | SSH 连接 |
| 7 | 配置 Windows SSH 免密登录 | 在服务器上添加 Windows 的公钥 | SSH 连接 |
| 8 | 重启 Phoenix Daemon | `systemctl --user restart phoenix-daemon` | SSH 连接 |
| 9 | 验证技能加载 | 通过 Hermes WebUI 测试 | 浏览器 |

### B. Claude Code 在 Windows 端操作

| # | 操作 | 工具 | 说明 |
|---|------|------|------|
| 1 | 打包 Hermes 3 技能文件 | Bash + tar/zip | 打包需要迁移的技能 |
| 2 | SCP 传到服务器 | Bash + scp | 传文件到 Hermes 1 |
| 3 | 停止 Hermes 3 Gateway | Bash | 结束本地 Gateway 进程 |
| 4 | 停止 Hermes 3 WebUI | Bash | 结束本地 WebUI 进程 |
| 5 | 清理已迁移的技能 | Bash | 删除本地已迁移的技能目录 |
| 6 | 修改 Claude Code 配置 | Edit | settings.json 指向 Hermes 1 |
| 7 | 创建备份接收目录 | Bash | `mkdir D:\hermes_backup` |
| 8 | 配置 SSH 免密到服务器 | Bash | 确认已有（已配置） |
| 9 | 测试 DeepSeek 对弈 | Bash | 在 Hermes 1 上运行对弈脚本 |
| 10 | 验证备份推送 | Bash | 手动触发 backup_to_win.sh |

### C. 需要你（Simon）手动操作的

| # | 操作 | 原因 |
|---|------|------|
| 1 | 确认 DeepSeek API Key 是否仍有效 | 可能已过期 |
| 2 | 确认哪些创意/研究技能要迁移 | 按需选择 |
| 3 | 确认 Hermes 1 的 Hermes Agent 版本兼容性 | 技能格式可能不同 |
| 4 | 服务器主板修好后验证备份恢复流程 | 物理操作 |

---

## 六、执行顺序

```
Phase 1: 迁移核心资产到 Hermes 1
  1.1 打包技能文件 → SCP 到服务器
  1.2 SSH 到服务器解压 + 配置
  1.3 合并 .env / 记忆 / 路由配置
  1.4 重启 Phoenix Daemon
  1.5 验证 DeepSeek 对弈可用
  ↓
Phase 2: 配置备份系统
  2.1 创建 backup_to_win.sh
  2.2 配置 Windows SSH 免密（反向）
  2.3 添加 crontab
  2.4 手动触发一次，验证
  ↓
Phase 3: Hermes 3 降级
  3.1 停止 Gateway + WebUI
  3.2 清理已迁移的技能
  3.3 修改 Claude Code 配置指向 Hermes 1
  3.4 保留 MCP 工具层
  3.5 验证 Claude Code 通过 Hermes 1 API 工作
  ↓
Phase 4: 验证 + 收尾
  4.1 端到端测试：Claude Code → Hermes 1 → DeepSeek 对弈
  4.2 测试备份恢复流程
  4.3 更新 CLAUDE.md 和记忆文件
```

---

## 七、风险和补充

### 风险点
1. **Hermes Agent 版本差异** — Hermes 1 和 3 的技能格式可能不完全兼容，需要验证
2. **DeepSeek API Key 泄露** — SKILL.md 中硬编码了 key，迁移后应改用环境变量
3. **备份 rsync 需要反向 SSH** — 服务器推送到 Windows 需要配置 Windows 端的 SSH 服务

### 你提到的补充
1. **备份不仅仅是存档** — 对，技能、配置、记忆都要备份，方案已覆盖
2. **Windows 端调取存档** — 降级后 Windows 通过 `D:\hermes_backup\` 直接读取，或通过 Hermes 1 API 查询
3. **服务器主板故障风险** — 备份方案确保 Windows 端有完整副本，6小时同步间隔可接受

### 额外建议
1. **DeepSeek Key 安全化** — 迁移后从 SKILL.md 中移除硬编码 key，改用 `.env` 中的 `DEEPSEEK_API_KEY`
2. **备份验证脚本** — Windows 端加一个定时检查，确认 `D:\hermes_backup\` 的文件新鲜度
3. **Hermes 1 的存档系统已有 Git 快照** — 每天2次的 Git commit 是额外保障，不用改
