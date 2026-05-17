---
name: skills-manage
description: 管理skills-manage桌面应用（Tauri）——数据库重置、跨节点配置、平台优先级。当用户提到skills-manage、技能管理器、OpenClaw技能管理时触发。
triggers:
  - skills-manage
  - 技能管理器
  - skill manager
  - openclaw skills
  - tauri app reset
  - skill-hub
  - claude-skill-hub
  - skill hub cli
---

# skills-manage 桌面应用管理

Tauri v2 桌面应用，用于统一管理多个AI编码平台的技能文件。

## 核心架构

```
React前端 (src/)  ──Tauri IPC──▶  Rust后端 (src-tauri/)  ──SQLx──▶  SQLite
```

- **源代码**: `/mnt/hdd/projects/skills-manage`（GitHub: iamzhihuix/skills-manage）
- **数据库位置**: `~/.skillsmanage/db.sqlite`（Tauri应用首次启动自动创建）
- **前端dev模式**: `pnpm dev`（端口24200，**纯前端，无Tauri后端，所有invoke()调用失败，看不到任何数据**）
- **完整应用**: `pnpm tauri dev`（含Rust后端，会初始化数据库）
- **⚠️ 浏览器访问localhost:24200只能看到空壳UI！** 必须通过Tauri webview窗口（VNC桌面）或Windows桌面应用才能操作数据

## 平台优先级（铁律）

| 优先级 | 平台 | 节点 | 路径 | 说明 |
|--------|------|------|------|------|
| **主要** | OpenClaw | Windows 3号 | `C:\Users\Administrator\.openclaw\skills` | 主要管理目标 |
| **主要** | Central Skills | Windows 3号 | `C:\Users\Administrator\.agents\skills` | 中央技能库 |
| 备份 | Hermes | Linux 1号 | `~/.hermes/skills` | 仅备份，不是管理目标 |

**不要把Linux端Hermes的技能批量安装到Windows端！** 之前犯过这个错误，导致188个技能被copy到Windows `.hermes/skills`，污染了数据库。

## 数据库重置（还原到初始状态）

当用户说"还原"/"重置"/"恢复默认"时，指的是重置数据库，不是git checkout。

### 最简还原法（推荐）

删除数据库 → 重启Tauri应用 → 自动扫描重建：

```bash
# Linux端
cp ~/.skillsmanage/db.sqlite ~/.skillsmanage/db.sqlite.bak  # 备份
rm ~/.skillsmanage/db.sqlite                                  # 删除
pkill -f skills-manage                                        # 停止应用
DISPLAY=:1 /mnt/hdd/projects/skills-manage/src-tauri/target/debug/skills-manage  # 重启，自动重建

# Windows端（通过ssh）
ssh administrator@192.168.0.107 "move C:\Users\Administrator\.skillsmanage\db.sqlite C:\Users\Administrator\.skillsmanage\db.sqlite.bak"
# 然后重启Windows上的skills-manage.exe
```

**⚠️ 不要用Python脚本手动灌入数据！** 之前这样做导致238条错误数据。让Tauri应用自己扫描才是正确的。

### 清理被污染的数据

如果Windows端被错误复制了Linux的技能文件：

```bash
ssh administrator@192.168.0.107 "rmdir /s /q C:\Users\Administrator\.hermes\skills"
```

然后再删除数据库重启应用。

### 数据库关键表

| 表 | 内容 |
|----|------|
| `agents` | 平台定义（27+内置 + 自定义） |
| `skills` | 技能记录（file_path, canonical_path, is_central） |
| `skill_installations` | 技能-平台安装关系（skill_id, agent_id, link_type） |
| `settings` | 应用设置（AI provider, API key, GitHub PAT等） |
| `scan_directories` | 扫描路径配置 |

### 常用查询

```bash
# 查看各平台安装的技能数量
sqlite3 ~/.skillsmanage/db.sqlite "SELECT agent_id, COUNT(*) FROM skill_installations GROUP BY agent_id ORDER BY COUNT(*) DESC;"

# 查看技能来源分布
sqlite3 ~/.skillsmanage/db.sqlite "SELECT 
  CASE 
    WHEN file_path LIKE '%.hermes/skills%' THEN 'hermes'
    WHEN file_path LIKE '%.openclaw/skills%' THEN 'openclaw'
    WHEN file_path LIKE '%.agents/skills%' THEN 'central'
    ELSE 'other'
  END as source, COUNT(*) FROM skills GROUP BY source;"

# 查看所有平台配置
sqlite3 ~/.skillsmanage/db.sqlite "SELECT id, display_name, category, global_skills_dir FROM agents ORDER BY category, display_name;"
```

## 陷阱与注意事项

### 0. ⚠️ 三个项目不要搞混！（最重要！每次必读！）

| 项目 | GitHub | 类型 | 端口 | 界面 | 功能 |
|------|--------|------|------|------|------|
| **skills-manage** | iamzhihuix/skills-manage | Tauri桌面应用 | 无（Rust后端直连文件系统） | 原生桌面窗口，9个页面（Platform/Central/Collections/Discover/Marketplace/Obsidian/Settings等） | **功能最全**，原生支持Hermes/Claude Code/OpenClaw等27+平台 |
| **skill-hub** | Backtthefuture/claude-skill-hub | Node.js Web服务 | 3456(Win)/3457(Linux) | 浏览器Web页面（"黄"字图标），功能简陋 | 基本列表+部署，**不是**skills-manage的Web版！ |
| **@emaxe/skill-hub** | emaxe/skill-hub | CLI/TUI终端工具 | 无 | 终端文字界面 | 原版，skill-hub的上游 |

**⚠️ 用户说"原装界面"指的是skills-manage Tauri桌面应用！** 3457端口的Web界面是skill-hub，功能少是正常的，不是被改坏了。

**⚠️ skills-manage原生就支持Hermes**（db.rs的builtin_agents里就有hermes定义），不需要像skill-hub那样手动patch agents.js和前端JS。

主人说"Skill Manager"时指的是skills-manage或skill-hub，**不是8090端口的资产管理器**！之前搞混导致浪费时间修错服务。

### 1. "还原"≠ git checkout
skills-manage是桌面应用，用户数据在SQLite数据库里，不在源代码里。用户说"还原"是指还原数据库/配置，不是还原源代码。

### 2. Vite dev server + Flask HTTP API（浏览器可访问）

`pnpm dev` 启动的24200端口是纯前端Vite dev server，原本没有Tauri Rust后端，所有 `invoke()` 调用都会失败。

**解决方案：Flask HTTP API层**

- `api_server.py` 运行在 **24202端口**，读取SQLite数据库，暴露完整REST端点
- 前端 `src/lib/tauri.ts` 已改造：`isTauriRuntime()` 为false时，`invoke()` 自动路由到 `http://localhost:24202/api`
- 所有store已移除 `isTauriRuntime()` 分支和fixture数据，统一走 `invoke()`
- **前端所有invoke必须从 `@/lib/tauri` 导入，禁止从 `@tauri-apps/api/core` 导入**（后者在浏览器中导致invoke未定义）

**systemd服务（开机自启）**：
```bash
# API服务
sudo systemctl enable skills-manage-api && sudo systemctl start skills-manage-api

# Web前端服务
sudo systemctl enable skills-manage-web && sudo systemctl start skills-manage-web
```
服务文件：`/etc/systemd/system/skills-manage-{api,web}.service`

**⚠️ Web服务启动前必须有 `.env` 文件**（设置 `VITE_API_BASE=http://192.168.0.194:24202/api`），否则Windows浏览器端所有API调用失败。

**URL**：
| 服务 | URL |
|------|-----|
| Web UI | http://192.168.0.194:24200/ |
| API | http://192.168.0.194:24202/ |

**完整API端点**：
| 端点 | 方法 | 说明 |
|------|------|------|
| GET /api/health | - | 健康检查 |
| GET /api/agents | - | 所有agent列表 |
| POST /api/agents | - | 添加自定义agent |
| DELETE /api/agents/:id | - | 删除agent |
| GET /api/scan-all | - | 扫描统计（触发real-scan） |
| GET /api/real-scan | - | 真实扫描文件系统 |
| GET /api/skill/:id/detail | - | 技能详情 |
| GET /api/scan-directories | - | 扫描目录列表 |
| POST /api/scan-directories | - | 添加扫描目录 |
| DELETE /api/scan-directories/:id | - | 删除扫描目录 |
| GET /api/custom-agents | - | 自定义agent列表 |
| POST /api/custom-agents | - | 创建自定义agent |
| PUT /api/custom-agents/:id | - | 更新自定义agent |
| DELETE /api/custom-agents/:id | - | 删除自定义agent |
| POST /api/sync-to-windows | - | 跨平台同步（Linux→Windows via SSH+SCP） |

**跨平台同步机制**：
- 使用 `sshpass + scp` 从Linux推送skill文件到Windows
- Windows目标路径：`C:\Users\Administrator\.hermes\skills\`
- 通过PowerShell创建目录（SSH单命令，完整引用避免shell解释`|`），SCP传输文件
- 同步单位：skill目录（整个`ai/skill-name/`两层结构）

**Hermes两层目录结构支持**：
- Hermes：`~/.hermes/skills/分类/skill名/SKILL.md`（如 `~/.hermes/skills/ai/course-correct-system/SKILL.md`）
- Claude Code：`~/.claude/skills/skill名/SKILL.md`（一层）
- real-scan自动检测并正确扫描

**前端invoke导入铁律**：所有Vue/TS文件必须从 `@/lib/tauri` 导入invoke，**禁止**从 `@tauri-apps/api/core` 导入。SettingsView.tsx曾因此全部API调用失败。

**⚠️ VITE_API_BASE跨机器访问铁律**：从Windows浏览器访问Linux端24200时，前端JS默认调 `http://localhost:24202/api` — 但localhost在Windows上指向Windows自己，不是Linux！必须在项目根目录创建 `.env` 文件：
```
VITE_API_BASE=http://192.168.0.194:24202/api
```
没有这个文件，Windows浏览器端所有API调用都会connection refused。Vite重启后才生效。

**SQLite schema注意**：`skill_installations`表没有`install_method`和`is_read_only`列！

### 3. Tauri桌面应用在无GUI的Linux上无法运行

在无GUI环境（纯SSH/VNC无GTK）下启动Tauri应用会panic：
```
Failed to initialize gtk backend!: BoolError { message: "Failed to initialize GTK" }
```

**解决方案**：
- Linux无头环境：使用 Flask HTTP API（24202端口）+ Vite前端（24200端口）方案
- 需要GUI时：通过VNC桌面（DISPLAY=:1）启动

### 4. Windows端 skills-manage.exe Session 0 陷阱

**⚠️ 通过SSH启动skills-manage.exe会跑在Session 0（服务会话），导致：**
- 窗口不显示（Session 0没有桌面交互）
- 扫描失败（数据库0条skills，所有agent的is_detected=0）
- 应用状态显示"Unknown"

**诊断**：
```bash
ssh administrator@192.168.0.107 "tasklist /FI \"IMAGENAME eq skills-manage.exe\" /V 2>nul"
# SessionId=0 = 问题！应该在用户桌面会话（SessionId=1）
```

**修复**：必须在用户桌面会话中启动，不能通过SSH的`start`命令。方法：
- 用户直接双击桌面快捷方式
- 或通过VNC远程操作启动
- 或用`PsExec -i 1`指定交互式会话

**验证扫描成功**：
```bash
scp administrator@192.168.0.107:"C:/Users/Administrator/.skillsmanage/db.sqlite" /tmp/check.db
sqlite3 /tmp/check.db "SELECT COUNT(*) FROM skills; SELECT id, is_detected FROM agents WHERE is_detected=1;"
# 应该有skills记录和detected agents
```

### 4b. Windows端 ERR_CONNECTION_REFUSED（裸exe无前端资源）

**⚠️ 这是v0.10.0最常见的启动问题！**

Windows Server上 `skills-manage-v0.10.0/skills-manage.exe` 启动后WebView2显示"无法访问此页面 / ERR_CONNECTION_REFUSED"。

**根因**：该exe是用 `cargo build` 构建的debug产物（34,587,648字节），**没有嵌入前端资源**。Tauri v2需要 `cargo tauri build` 才会嵌入 `frontendDist`（`../dist`）到exe中。裸exe运行时尝试加载内嵌资源失败，WebView2显示空白页。

**验证方法**：
```bash
# 检查exe是否嵌入了前端资源（有TAURI_DIST标识=正确构建）
strings skills-manage.exe | grep -c "TAURI_DIST"
# 0 = 裸exe，没有嵌入前端
# >0 = 正确构建
```

**临时修复（dev模式，重启后失效）**：

两步启动：先启动vite dev server，再设置环境变量启动exe：

```bash
# 步骤1：启动vite dev server（24200端口）
# 在Windows上用schtasks（因为SSH启动的进程在Session 0）
# 创建 bat 文件：
cat > /tmp/vite-dev-start.bat << 'BATEOF'
@echo off
set PATH=C:\Program Files\nodejs;C:\Users\Administrator\AppData\Roaming\npm;%PATH%
cd /d C:\Users\Administrator\skills-manage
"C:\Program Files\nodejs\node.exe" node_modules\vite\bin\vite.js --host 0.0.0.0 --port 24200
BATEOF
scp /tmp/vite-dev-start.bat administrator@192.168.0.107:C:/Users/Administrator/vite-dev-start.bat

# 用schtasks启动（获得桌面会话）
ssh administrator@192.168.0.107 "schtasks /create /tn ViteDev /tr C:\Users\Administrator\vite-dev-start.bat /sc once /st 00:00 /f /rl highest"
ssh administrator@192.168.0.107 "schtasks /run /tn ViteDev"
# 等待10秒确认24200端口监听
sleep 10 && ssh administrator@192.168.0.107 "netstat -ano | findstr :24200"

# 步骤2：设置TAURI_DEV_SERVER_URL后启动skills-manage
# 创建 bat 文件：
cat > /tmp/run-skills-manage-dev.bat << 'BATEOF'
@echo off
set PATH=D:\Users\Administrator\.cargo\bin;C:\Users\Administrator\AppData\Roaming\npm;D:\Users\Administrator\AppData\Roaming\npm;E:\NodePackages;C:\Program Files\nodejs;%PATH%
set HOME=C:\Users\Administrator
set USERPROFILE=C:\Users\Administrator
set TAURI_DEV_SERVER_URL=http://localhost:24200
cd /d C:\Users\Administrator\skills-manage\src-tauri
D:\Users\Administrator\.cargo\bin\cargo.exe run --no-default-features
BATEOF
scp /tmp/run-skills-manage-dev.bat administrator@192.168.0.107:C:/Users/Administrator/run-skills-manage-dev.bat

ssh administrator@192.168.0.107 "schtasks /create /tn RunSkillsManage /tr C:\Users\Administrator\run-skills-manage-dev.bat /sc once /st 00:00 /f /rl highest"
ssh administrator@192.168.0.107 "schtasks /run /tn RunSkillsManage"
# 编译约1分钟（有缓存时），然后自动启动
```

**验证扫描成功**：
```bash
scp -q administrator@192.168.0.107:"C:/Users/Administrator/.skillsmanage/db.sqlite" /tmp/check.db
sqlite3 /tmp/check.db "SELECT COUNT(*) FROM skills; SELECT id FROM agents WHERE is_detected=1;"
# 应该有100+ skills 和 20+ detected agents（包括hermes）
```

**永久修复（推荐）**：用 `cargo tauri build` 构建正式安装包：
```bash
# 在Windows上（需要Rust + Node.js + pnpm）
cd C:\Users\Administrator\skills-manage
cargo tauri build
# 产物在 src-tauri/target/release/bundle/ 下（MSI或NSIS安装包）
# 构建后的exe会嵌入前端资源，不需要dev server
```

**⚠️ schtasks环境陷阱**：
- schtasks运行的进程环境变量不完整，PATH中缺少cargo/pnpm/node路径
- **必须在bat文件中显式设置PATH**，使用完整路径
- `cargo tauri dev` 的 `beforeDevCommand`（`pnpm dev`）在schtasks环境下也会因PATH问题失败
- 解决方案：先单独启动vite dev server，再用 `cargo run` + `TAURI_DEV_SERVER_URL` 启动

**替代方案**：如果Tauri桌面应用在Windows Server上无法正常工作，可在Linux端通过VNC桌面运行skills-manage，或使用Flask HTTP API方案（24200/24202端口）。**不要用skill-hub Web界面作为替代**——那是完全不同的项目，功能少很多。

**验证skill-hub是否正常运行**：
```bash
# 检查进程和端口
ssh administrator@192.168.0.107 "tasklist /fi \"imagename eq node.exe\""
ssh administrator@192.168.0.107 "netstat -ano | findstr \":3456\""
```

**启动skill-hub**（如果未运行）：
```bash
ssh administrator@192.168.0.107 "start /b D:\\Users\\Administrator\\AppData\\Roaming\\npm\\skill-hub.cmd > C:\\Users\\Administrator\\skill-hub-out.txt 2>&1"
sleep 5
ssh administrator@192.168.0.107 "netstat -ano | findstr \":3456\""
```

### 5. Chrome CDP启动陷阱（VNC桌面）

在VNC桌面启动Chrome CDP时，如果之前有Chrome实例异常退出，`SingletonLock`文件会导致9222端口不监听：

```bash
# 错误：9222端口不监听
google-chrome --remote-debugging-port=9222 ...

# 正确：清理锁文件或用临时profile
rm -f ~/.config/google-chrome/SingletonLock
google-chrome --remote-debugging-port=9222 --user-data-dir=/tmp/chrome-debug-profile --no-first-run ...
```

验证CDP是否可用：`curl -s http://127.0.0.1:9222/json/version`

### 4. copy vs symlink
- `symlink`（junction）：指向central目录，一个源多处引用
- `copy`：独立副本，占用额外磁盘空间
- 之前错误操作把Linux端技能全部copy到Windows，导致数据膨胀

### 4. 跨节点数据库位置
- Windows 3号: `C:\Users\Administrator\.skillsmanage\db.sqlite`
- Linux 1号: `~/.skillsmanage/db.sqlite`（Tauri应用首次启动自动创建）

### 5. Linux端编译Tauri应用
Linux端需要Rust环境和系统依赖才能编译运行Tauri：

```bash
# 1. 修复Rust环境（如果.rustup指向不存在的挂载点）
rm ~/.rustup && curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y
source ~/.cargo/env

# 2. 安装Tauri系统依赖
sudo apt-get install -y libgtk-3-dev libwebkit2gtk-4.1-dev librsvg2-dev patchelf libssl-dev

# 3. 编译（首次约5-10分钟）
cd /mnt/hdd/projects/skills-manage/src-tauri && cargo build

# 4. 运行（需要VNC桌面环境DISPLAY=:1）
DISPLAY=:1 /mnt/hdd/projects/skills-manage/src-tauri/target/debug/skills-manage
```

### 6. 跨平台技能管理（Linux管理Windows技能）
通过sshfs挂载Windows端目录，然后在Linux端Tauri应用中管理：

```bash
# 1. 挂载Windows用户目录
sudo mkdir -p /mnt/win-skills && sudo chown simon:simon /mnt/win-skills
# 需要先在/etc/fuse.conf取消注释 user_allow_other
sudo sed -i 's/#user_allow_other/user_allow_other/' /etc/fuse.conf
sshfs administrator@192.168.0.107:"C:/Users/Administrator" /mnt/win-skills -o allow_other

# 2. 添加自定义agent到数据库（Windows平台）
sqlite3 ~/.skillsmanage/db.sqlite "INSERT OR REPLACE INTO agents 
  (id, display_name, category, global_skills_dir, icon_name, is_detected, is_builtin, is_enabled) 
  VALUES ('win-openclaw', 'OpenClaw (Windows)', 'lobster', '/mnt/win-skills/.openclaw/skills', 'openclaw', 1, 0, 1);"

# 3. 扫描并灌入技能数据（Python脚本方式，见references/cross-platform-sync.md）
```

### 7. 数据库直接操作（绕过Tauri UI）
当需要批量灌入或修复数据时，可直接操作SQLite：

```bash
# 清空技能数据（保留agent配置）
sqlite3 ~/.skillsmanage/db.sqlite "DELETE FROM skill_installations; DELETE FROM agent_skill_observations; DELETE FROM skills;"

# 查看各平台技能数量
sqlite3 ~/.skillsmanage/db.sqlite "SELECT agent_id, COUNT(*) FROM skill_installations GROUP BY agent_id ORDER BY COUNT(*) DESC;"

# 查看Windows端挂载后的技能
ls /mnt/win-skills/.openclaw/skills/
ls /mnt/win-skills/.agents/skills/
```

## Windows端安装/重装（v0.10.0）

### 完整安装流程

```bash
# 1. 下载release zip（~8MB，不含exe）
wget -O /tmp/skills-manage-win.zip \
  "https://github.com/iamzhihuix/skills-manage/releases/download/v0.10.0/skills-manage_0.10.0_windows_x64.zip"

# 2. 上传到Windows
scp /tmp/skills-manage-win.zip Administrator@192.168.0.107:C:/Users/Administrator/skills-manage-v0.10.0.zip

# 3. 在Windows上解压
ssh Administrator@192.168.0.107 "powershell -Command 'Expand-Archive -Path C:\\Users\\Administrator\\skills-manage-v0.10.0.zip -DestinationPath C:\\Users\\Administrator\\skills-manage-v0.10.0 -Force'"

# 4. 验证exe
ssh Administrator@192.168.0.107 "powershell -Command '(Get-Item C:\\Users\\Administrator\\skills-manage-v0.10.0\\skills-manage.exe).Length'"
# 期望: 24000000+ (约24MB)

# 5. 创建桌面快捷方式（写脚本文件执行，不用SSH内联PowerShell）
```

### ⚠️ MSI包不含exe

MSI安装包（skills-manage_0.10.0_windows_x64.msi）只有约10MB，是引导程序，运行时下载WebView2。**不包含exe**。用zip包部署。

### 桌面快捷方式创建（Windows）

两种方式，推荐Chrome App模式（更像原生应用）：

**方式1（推荐）：.lnk + Chrome --app模式**
```bash
# Chrome --app模式：无地址栏，更像桌面应用
sshpass -p 'Yxh6557259' ssh -o StrictHostKeyChecking=no Administrator@192.168.0.107 \
  'powershell -Command "$s=New-Object -ComObject WScript.Shell; $l=$s.CreateShortcut(\"G:\\Users\\Administrator\\Desktop\\Skills-Manage.lnk\"); $l.TargetPath=\"C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe\"; $l.Arguments=\"--app=http://192.168.0.194:24200/\"; $l.Save()"'
```

**方式2：.url 格式（简单但只是浏览器标签页）**
```bash
ssh administrator@192.168.0.107 "powershell -Command \"Set-Content -Path 'C:\Users\Administrator\Desktop\skills-manage.url' -Value '[InternetShortcut]','URL=http://192.168.0.194:24200','IconIndex=0' -Encoding ASCII\""
```

**快捷方式地址**：`http://192.168.0.194:24200`（Vite前端，连Flask API 24202端口），不是3457（那是skill-hub，另一个项目）。

**⚠️ 3457端口是skill-hub，不是skills-manage！** 用户已多次搞混。3457的Web界面功能简陋是正常的，那根本不是skills-manage。
**快捷方式地址**：`http://192.168.0.194:24200`（Vite前端，连Flask API 24202端口），不是3457（那是skill-hub，另一个项目）。

### 数据库损坏的症状与修复

**症状**：应用只能识别1-2个skill，扫描结果远少于实际skill数量

**根因A**：`.skillsmanage/db.sqlite` 主文件丢失，只剩 `db.sqlite-shm`（WAL共享内存文件）

**诊断A**：
```powershell
Get-ChildItem C:\\Users\\Administrator\\.skillsmanage
# 损坏时只有 db.sqlite-shm 和备份文件，db.sqlite 不存在
```

**根因B**：主文件存在但只有4KB（空壳），同时存在大型WAL文件（如1.6MB）。应用异常退出时WAL未checkpoint，数据库实际内容全在WAL里。**单独复制db.sqlite到另一台机器无法读取**，因为WAL依赖shm文件和同一个SQLite连接才能应用。

**诊断B**：
```bash
# Linux检查
ls -la ~/.skillsmanage/db.sqlite*
# 空壳: db.sqlite 4KB + db.sqlite-wal 1.6MB + db.sqlite-shm 32KB

# Windows检查
ssh administrator@192.168.0.107 "Get-Item C:\\Users\\Administrator\\.skillsmanage\\db.sqlite | Select-Object Length"
# 期望 >100KB，正常；只有4KB=空壳
```

**修复**：
1. 删除所有db.sqlite*文件（主文件、shm、wal、bak）
2. 启动应用，会自动重建干净的数据库

**⚠️ 不要单独复制db.sqlite到其他机器试图查询！** WAL不会跟着走。需要整个目录一起复制，或者在源机器上先 `sqlite3 db.sqlite "PRAGMA wal_checkpoint(FULL);"` 把WAL合并回主文件。

### 验证应用可正常启动

```powershell
# 用Start-Process -PassThru检查进程是否还在运行
$proc = Start-Process "C:\Users\Administrator\skills-manage-v0.10.0\skills-manage.exe" -PassThru
Start-Sleep -Seconds 3
if (!$proc.HasExited) {
    Write-Host "OK - PID:" $proc.Id
    Stop-Process $proc.Id -Force
} else {
    Write-Host "CRASHED - exit code:" $proc.ExitCode
}
```

### 自动扫描的Skills目录

skills-manage首次启动时会自动扫描并检测这些平台的skills：

| 平台 | 路径 | 约skill数 |
|------|------|-----------|
| Hermes | `~/.hermes/skills` | ~23 |
| OpenClaw | `~/.openclaw/skills` | ~11 |
| Claude Code | `~/.claude/skills` | ~25 |

应用数据目录：`C:\Users\Administrator\.skillsmanage\`（app运行后创建db.sqlite）

## 开发命令

```bash
cd /mnt/hdd/projects/skills-manage
pnpm install              # 安装依赖
pnpm dev                  # 前端dev模式（端口24200，⚠️纯前端无后端）
pnpm tauri dev            # 完整Tauri开发模式（需要Rust环境）
pnpm validate             # 验证
pnpm test                 # Vitest测试
cd src-tauri && cargo test  # Rust后端测试
```

## skill-hub CLI（命令行工具）

skillmanager 项目包含两个组件：桌面应用（skills-manage）和 CLI 工具（skill-hub）。

### ⚠️ npm全局安装的包dist不完整

`npm install -g claude-skill-hub` 安装的 v0.3.0 包 dist 不完整，缺少 `sync.js` 等关键文件，运行时报 `ERR_MODULE_NOT_FOUND`。

**必须从源码构建**：

```bash
# Linux端
cd /tmp && rm -rf skillmanager
git clone https://github.com/Backtthefuture/skillmanager.git
cd skillmanager && npm install && npm run build && npm install -g .

# Windows端（PowerShell）
cd C:\Users\Administrator
Remove-Item -Recurse -Force skillmanager -ErrorAction SilentlyContinue
git clone https://github.com/Backtthefuture/skillmanager.git
cd skillmanager; npm install; npm run build; npm install -g .
```

验证：运行 `skill-hub` 应输出 `Found N skills` 和 Web UI 地址

### 实际扫描结果（2026-05-09验证，集中管理已启用）

| 节点 | 端口 | 本地skills | 远程skills | 总计 |
|------|------|-----------|-----------|------|
| Linux 1号 | 3457 | 106 | 40(Windows) | 146 |
| Windows 3号 | 3456 | 40 | 106(Linux) | 146 |

## 安装位置（已验证可工作）

| 节点 | 路径 | 资产ID |
|------|------|--------|
| Linux 1号 | `/home/simon/.npm-global/bin/skill-hub` → `/home/simon/.npm-global/lib/node_modules/claude-skill-hub/dist/server/index.js` | A0315 |
| Windows 3号 | `D:\Users\Administrator\AppData\Roaming\npm\node_modules\claude-skill-hub\dist\server\index.js` | A0315 |

**Linux端**: systemd服务 `skill-hub.service`，监听 `0.0.0.0:3457`（因3456被openrouter-proxy占）
**Windows端**: schtasks开机任务 `SkillHub`，监听 `0.0.0.0:3456`

## 三大坑（2026-05-09确诊修复）

### 坑1：端口被占用 → 自动跳号

skill-hub 启动时会检测端口是否可用：

```
⚠️  Port 3456 in use, trying 3457...
🚀 Claude Skill Hub running at http://localhost:3457
```

Linux端3456被 openrouter-proxy (PID 1406, root) 长期占用，所以实际跑在3457。

**占用进程确认**：
```bash
# Linux
sudo ss -tlnp | grep 3456
# 或
sudo lsof -i:3456

# Windows
netstat -ano | findstr :3456
```

**不要杀 openrouter-proxy**（OpenClaw太子系统的API代理），让skill-hub跳号即可。

### 坑2：host绑定127.0.0.1 → 外部无法访问

`dist/server/index.js` 第103行：
```javascript
await app.listen({ port, host: '127.0.0.1' });  // ← 只允许本地访问
```

**必须改成**：
```javascript
await app.listen({ port, host: '0.0.0.0' });    // ← 允许外部访问
```

两台都要改：
- Linux: `/home/simon/.npm-global/lib/node_modules/claude-skill-hub/dist/server/index.js`
- Windows: `D:\Users\Administrator\AppData\Roaming\npm\node_modules\claude-skill-hub\dist\server\index.js`

### 坑3：防火墙拦截端口 → 访问被拒绝

Linux端 iptables+nftables 双层防火墙。PORT_GUARD 链末尾有 REJECT 规则：

```
ACCEPT  tcp  --  0.0.0.0/0  0.0.0.0/0  tcp dpt:3456   ← 3456已放行
REJECT  tcp  --  0.0.0.0/0  0.0.0.0/0  tcp dpts:1:49151 reject-with tcp-reset
```

新增端口（如3457）必须在 REJECT 规则**之前**插入：

```bash
# iptables
sudo iptables -I PORT_GUARD <REJECT规则行号前> -p tcp --dport 3457 -j ACCEPT
sudo iptables -I PORT_GUARD <REJECT规则行号前> -p udp --dport 3457 -j ACCEPT

# nftables
sudo nft add rule inet port_guard input tcp dport 3457 accept
sudo nft add rule inet port_guard input udp dport 3457 accept
```

**行号查询**：
```bash
sudo iptables -L PORT_GUARD -n --line-numbers | grep -E "3456|3457|REJECT"
```

**⚠️ nftables规则重启丢失！** 必须持久化：
```bash
# 保存当前规则
sudo nft list ruleset > /etc/nftables.conf
sudo systemctl enable nftables.service
```

### 坑4：远程扫描死循环（/api/scan → /api/scan → ...）

**症状**：`/api/scan` 请求超时，byNode为空，远程节点skills不显示

**根因**：`dist/server/scanner/remote.js` 第35行调用远程节点的`/api/scan`：
```javascript
const data = await httpGetJson(`${nodeConfig.url}/api/scan`, 15000);
```
这会触发远程节点的`fullScan()`，远程节点又会扫描它的远程节点（即本机）→ 死循环！

**修复**：改为调用`/api/skills`（返回缓存结果，不触发新扫描）：
```javascript
const data = await httpGetJson(`${nodeConfig.url}/api/skills`, 15000);
```

**两端都要改**：
- Linux: `/home/simon/.npm-global/lib/node_modules/claude-skill-hub/dist/server/scanner/remote.js`
- Windows: `D:\Users\Administrator\AppData\Roaming\npm\node_modules\claude-skill-hub\dist\server\scanner\remote.js`

### 坑5：本地skills全被标记为linux节点

**症状**：Windows端byNode显示`{'linux': 142}`，自己的36个本地skills也标为linux

**根因**：`dist/server/scanner/discovery.js` 第147行硬编码`node: 'linux'`：
```javascript
node: 'linux', // 默认本地节点，后面fullScan()会覆盖
```
但`fullScan()`中的覆盖逻辑是`if (!s.node) s.node = localNodeId`——因为node已有值'linux'，条件不成立，localNodeId永远不会覆盖！

**修复**：改为空字符串，让fullScan正确覆盖：
```javascript
node: '', // 默认空，由fullScan()根据localNodeId覆盖
```

### 坑6：Windows nodes.json BOM导致JSON.parse失败

**症状**：Windows端读取nodes.json后fallback到默认配置（local=linux），自定义配置无效

**根因**：PowerShell `Set-Content` 和 Windows Node.js `writeFileSync` 默认写UTF-8 with BOM（`EF BB BF`前缀），导致`JSON.parse`失败，代码fallback到默认配置

**修复**：从Linux端创建无BOM的nodes.json，SCP传到Windows：
```bash
# Linux端创建
cat > /tmp/win-nodes.json << 'EOF'
{"nodes":[{"id":"windows","type":"local","url":"http://localhost:3456"},{"id":"linux","type":"remote","url":"http://192.168.0.194:3457","sshHost":"192.168.0.194","sshUser":"simon"}]}
EOF

# SCP传输（保证无BOM）
scp /tmp/win-nodes.json Administrator@192.168.0.107:"C:/Users/Administrator/.config/skill-hub/nodes.json"
```

**⚠️ 永远不要用PowerShell/Node.js写Windows端的JSON配置文件！** 用SCP从Linux传。

### 坑7：Windows端skill-hub服务挂了（3456端口无监听）

**症状**：Windows桌面上的skills-manage或浏览器访问`localhost:3456`连接失败，`netstat -ano | findstr :3456`只显示SYN_SENT没有LISTENING

**诊断**：
```bash
# 从Linux检查Windows端口
ssh administrator@192.168.0.107 "netstat -ano | findstr :3456"
# 正常：有 LISTENING 行
# 异常：只有 SYN_SENT（客户端在尝试连接但无服务端）
```

**修复**：重新启动skill-hub
```bash
# 方法1：通过bat脚本（推荐）
ssh administrator@192.168.0.107 "cmd /c C:\Users\Administrator\start-skill-hub.bat"

# 方法2：直接启动（SSH需用&&连接set命令，不能用&）
ssh administrator@192.168.0.107 "set SKILL_HUB_NO_OPEN=1&& set HTTP_PROXY=&& set HTTPS_PROXY=&& set http_proxy=&& set https_proxy=&& node D:\Users\Administrator\AppData\Roaming\npm\node_modules\claude-skill-hub\dist\server\index.js"
# 注意：SSH执行node会挂起，需用background=true或bat脚本
```

**验证**：
```bash
# 等3秒后检查端口
ssh administrator@192.168.0.107 "netstat -ano | findstr :3456"
# 应看到 LISTENING

# API健康检查
curl -s http://192.168.0.107:3456/api/health
# 应返回 {"status":"ok"}
```

**⚠️ schtasks "SkillHub" 开机自启可能失效**：Windows重启后skill-hub可能没自动启动，需要手动检查。

### 坑8：Hermes不在Agent类型列表中（skill-hub扫描结果缺失Hermes skills）

**症状**：skills-manage的Agent类型筛选只有Claude Code、Codex、OpenClaw，完全没有Hermes选项。API返回`byAgent: {claude-code:135, openclaw:9, codex:2}`。

**根因（两层）**：只改后端`agents.js`不够！前端JS是打包后硬编码的，根本不认识Hermes。详见 → `references/skill-hub-hermes-fix.md`

**修复**：在两端的`agents.js`中openclaw定义之后插入hermes条目：
```javascript
// Linux端
sed -i '/id: .openclaw./,/^    },/ { /^    },/ a\    {\n        id: '\''hermes'\'',\n        name: '\''Hermes'\'',\n        icon: '\''🤠'\'',\n        globalPaths: ['\''.hermes/skills'\''],\n        projectPaths: [],\n    },
}' /home/simon/.npm-global/lib/node_modules/claude-skill-hub/dist/server/scanner/agents.js

# Windows端：用Python脚本（避免PowerShell BOM问题）
python3脚本添加到agents.js的openclaw块之后
```

**验证**：
```bash
# 两端都验证
curl -s http://192.168.0.107:3456/api/skills | python3 -c "
import sys,json; d=json.load(sys.stdin)
print(f'byAgent: {d[\"stats\"].get(\"byAgent\",{})}')"
# 应看到 hermes: <N> 在列表中
```

**⚠️ skill-hub更新会被覆盖**：因为改的是`node_modules/dist/`构建产物，`npm update`会覆盖修改。需要每次更新后重新应用。

### 验证清单

```bash
# 1. 进程在跑
sudo ss -tlnp | grep 3457   # Linux
netstat -ano | findstr :3456  # Windows

# 2. 端口可连（本地）
curl http://127.0.0.1:3457/api/health
# Windows: curl http://127.0.0.1:3456/api/health

# 3. 端口可连（外部）
curl http://192.168.0.194:3457/api/health    # Linux
curl http://192.168.0.107:3456/api/health     # Windows

# 4. Web UI可访问
curl http://192.168.0.194:3457/ | grep "<title>"
curl http://192.168.0.107:3456/ | grep "<title>"

# 5. 扫描结果正常
curl -s http://192.168.0.194:3457/api/scan | python3 -c "import sys,json; d=json.load(sys.stdin); print(f'Skills: {d[\"stats\"][\"total\"]}')"
```

## Windows远程调试详情

SSH远程操作Windows节点的技巧、SSH隧道方案、API调试过程记录：→ `references/skill-hub-windows-debug.md`

## 持久化部署

### Linux: systemd

```bash
# /etc/systemd/system/skill-hub.service
[Unit] Description=Skill Hub Web UI
[Service] Environment=PORT=3457 Environment=SKILL_HUB_NO_OPEN=1
ExecStart=/usr/bin/node /home/simon/.npm-global/lib/node_modules/claude-skill-hub/dist/server/index.js
Restart=on-failure RestartSec=5 User=simon
[Install] WantedBy=multi-user.target
```

```bash
sudo cp skill-hub.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable skill-hub
sudo systemctl start skill-hub
```

### Windows: schtasks

```bash
# 创建启动脚本 C:\Users\Administrator\start-skill-hub.bat
@echo off
set SKILL_HUB_NO_OPEN=1
start /min node D:\Users\Administrator\AppData\Roaming\npm\node_modules\claude-skill-hub\dist\server\index.js

# 创建开机自启任务
schtasks /create /tn "SkillHub" /tr "C:\Users\Administrator\start-skill-hub.bat" /sc onstart /ru Administrator /rl highest /f
schtasks /run /tn "SkillHub"
```

- `skill-hub` — 启动Web服务器+UI，自动扫描所有平台的skills目录
- 启动后输出：`Found N skills (X/Y locations, Zms)` + `Web UI: http://localhost:3456`
- 支持 Hermes / Claude Code / OpenClaw 的 skill 目录
- `skill-hub --version` 也会启动服务器（不单独输出版本号）
- 如果3456端口被占用，自动尝试3457

### skill-hub API端点（源码验证）

| 端点 | 方法 | 说明 |
|------|------|------|
| `/` | GET | 返回 `{"status":"ok","proxy":"...","model":"...","port":3456}` — 配置状态，非Web UI |
| `/api/scan` | GET | 触发全量扫描，返回skills列表+统计（⚠️ 远程扫描不要调此端点，会死循环！） |
| `/api/skills` | GET | 获取skills，支持 `?scope=&source=&agent=&category=&node=linux&search=` 过滤 |
| `/api/skills/:id` | GET | 单个skill详情 |
| `/api/deploy` | POST | 部署单个skill到远程节点，body: `{skillName, skillPath, targetNodeId, targetAgent?, targetScope?}` |
| `/api/deploy/batch` | POST | 批量部署，body: `{deploys: [{skillName, skillPath, targetNodeId, ...}]}` |
| `/api/skills/install-remote` | POST | 远程节点接收部署（内部端点，deploy路由调此） |
| `/api/nodes` | GET | 获取节点配置 |
| `/ws` | WebSocket | 实时推送skills变更事件 |

⚠️ **根路径 `/` 不重定向到Web UI**，直接返回JSON。Web UI的实际入口是 `/index.html`。

- `skill-hub` — 启动Web服务器+UI，自动扫描所有平台的skills目录
- 启动后输出：`Found N skills (X/Y locations, Zms)` + `Web UI: http://localhost:3456`
- 支持 Hermes / Claude Code / OpenClaw 的 skill 目录
- `skill-hub --version` 也会启动服务器（不单独输出版本号）
- 如果3456端口被占用，自动尝试3457

## 集中管理架构（已实现 ✅ 2026-05-09）

**用户需求（2026-05-09）**：skill-hub装在Linux服务器上，同时扫描Linux+Windows两台电脑的skill，实现集中管理。

### 核心需求（全部已实现）

1. **单一入口** ✅：Linux服务器上的skill-hub同时扫描两端skill
2. **侧边栏来源分类** ✅：全部 / 🐧 Linux(1号) / 🪟 Windows(3号) — 按来源节点过滤
3. **Linux→Windows同步** ✅：单个/批量部署skill到Windows（HTTP方式优先，SSH回退）
4. **四套Agent的skill都要到位** ✅：Linux有Hermes+CC，Windows也有Hermes+CC

### 当前运行状态

| 端 | 端口 | Skills | byNode |
|---|---|---|---|
| Linux | 3457 | 146 | linux:106, windows:40 |
| Windows | 3456 | 146 | windows:40, linux:106 |

### 技术实现

- Linux端skill-hub通过HTTP调用Windows端`/api/skills`获取远程skills
- 前端侧边栏已有节点维度过滤（`nodeFilter` state + `byNode` stats）
- 部署机制：`/api/deploy` → 先尝试HTTP(`install-remote`) → 失败回退SSH(zip+sftp+解压)
- 节点筛选API：`/api/skills?node=linux` / `?node=windows`

### Windows端skill目录

| Agent | Windows路径 | Linux对应路径 |
|-------|-------------|---------------|
| Hermes | `C:\Users\Administrator\.hermes\skills` | `~/.hermes/skills` |
| Claude Code | `C:\Users\Administrator\.claude\skills` | `~/.claude/skills` |
| OpenClaw | `C:\Users\Administrator\.openclaw\skills` | `~/.openclaw/skills` |

## 参考文档

- `references/db-reset-2026-05-07.md` — 数据库还原操作记录
- `references/cross-platform-sync.md` — Linux端管理Windows技能（sshfs挂载+数据库灌入）
- `references/http-api-layer.md` — Flask HTTP API层架构（浏览器访问方案）
- `references/skill-hub-cli.md` — skill-hub CLI 安装与踩坑记录
- `references/skill-hub-hermes-fix.md` — Hermes Agent注册缺失（两层修复：后端agents.js + 前端F0/Bx）
- `references/skill-hub-windows-debug.md` — Windows端skill-hub远程调试（API端点/SSH稳定性/WAL问题）
- `references/skills-manage-vs-skillhub-architecture.md` — 三个项目架构区别详解（skills-manage/skill-hub/@emaxe/skill-hub）+ Session 0问题诊断
- `references/skills-manage-bare-exe-fix.md` — 裸exe（cargo build产物）ERR_CONNECTION_REFUSED诊断与dev模式启动修复
- `references/skill-hub-centralized-mgmt.md` — 集中管理调试记录（死循环bug/节点标记bug/BOM问题/部署验证）
