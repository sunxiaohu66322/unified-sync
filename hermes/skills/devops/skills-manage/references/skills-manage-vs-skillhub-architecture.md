# skills-manage vs skill-hub 架构混淆诊断（2026-05-10）

## 事件

用户打开Windows桌面上的skills-manage，发现界面和"原装"不一样，功能少、卡顿、Hermes需要手动调出来。实际原因是用户在浏览器访问 `http://192.168.0.194:3457/` 看到的是 skill-hub 的Web界面，不是 skills-manage Tauri桌面应用。

## 三个项目的关键区别

### skills-manage (iamzhihuix/skills-manage)
- **类型**：Tauri v2 桌面应用
- **后端**：Rust，直接扫描文件系统（不依赖任何HTTP API）
- **数据库**：`~/.skillsmanage/db.sqlite`（SQLite，由Rust SQLx管理）
- **前端**：React + TypeScript，通过Tauri IPC调用Rust命令
- **功能页面**：9个（Platform, Central Skills, Collections, Discover, Marketplace, Obsidian, Settings, SkillDetail, CollectionsList）
- **Hermes支持**：原生内置（`db.rs` 的 `builtin_agents()` 函数中就有 hermes 定义，category="lobster"）
- **Agent扫描**：`scanner.rs` 的 `scan_roots_for_agent()` 根据每个agent的 `global_skills_dir` 直接扫描文件系统
- **安装位置**：
  - Linux: `/mnt/hdd/projects/skills-manage/`（源码），编译后 `src-tauri/target/debug/skills-manage`
  - Windows: `C:\Users\Administrator\skills-manage-v0.10.0\skills-manage.exe`

### skill-hub (Backtthefuture/claude-skill-hub)
- **类型**：Node.js Web服务
- **后端**：Express/Fastify，通过 `agents.js` 定义扫描路径
- **数据库**：无持久化（每次启动重新扫描）
- **前端**：打包后的SPA（`index-C7XcKq9h.js`），功能简陋
- **功能**：基本列表、部署、节点管理
- **Hermes支持**：原版没有，需要手动patch `agents.js` 和前端JS
- **端口**：3456(Windows)/3457(Linux)
- **图标**：黄色方块"黄"字

### @emaxe/skill-hub (emaxe/skill-hub)
- **类型**：CLI/TUI终端工具
- **npm包名**：`@emaxe/skill-hub`（v0.1.19）
- **无Web界面**
- **是skill-hub的上游原版**

## Windows端 skills-manage.exe 的 Session 0 问题

通过SSH的`start`命令启动skills-manage.exe时，进程跑在Session 0（Windows服务会话）：
- SessionId=0，没有桌面交互
- 窗口不显示
- 扫描失败：数据库中0条skills，所有agent的is_detected=0
- 原因：Session 0可能缺少某些用户环境变量或文件系统权限

**正确启动方式**：用户在桌面双击快捷方式，或通过VNC远程操作。

## 数据库对比

| 指标 | Linux skills-manage | Windows skills-manage (Session 0启动) |
|------|---------------------|--------------------------------------|
| skills表记录 | 220 | 0 |
| agent_skill_observations | 132 | 0 |
| detected agents | 19 | 0 |
| hermes is_detected | 1 | 0 |

Windows端路径配置是对的（`C:\Users\Administrator\.claude/skills`等），文件也存在，但扫描就是0条——Session 0环境问题。

## 教训

1. **不要把skill-hub的Web界面当成skills-manage的界面**——它们是完全不同的项目
2. **skills-manage原生支持Hermes**——不需要像skill-hub那样手动patch
3. **Windows上通过SSH启动GUI应用会跑在Session 0**——必须在用户桌面会话中启动
4. **3457端口的Web界面功能少是正常的**——不是被改坏了，skill-hub就长这样

## v0.10.0 裸exe问题（2026-05-10确诊）

`C:\Users\Administrator\skills-manage-v0.10.0\skills-manage.exe` 是 `cargo build` 的debug产物，**没有嵌入前端资源**。启动后WebView2显示 `ERR_CONNECTION_REFUSED`。

**修复**：设置 `TAURI_DEV_SERVER_URL=http://localhost:24200` 环境变量 + 先启动vite dev server，然后用 `cargo run` 启动。详见 → `references/skills-manage-bare-exe-fix.md`

**永久修复**：用 `cargo tauri build` 构建正式安装包（嵌入前端资源）。
