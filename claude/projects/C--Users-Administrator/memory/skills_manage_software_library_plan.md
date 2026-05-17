---
name: Skills-Manage 软件库扩展方案
description: 给 skills-manage 项目新增"软件库"标签页的完整方案，包括前因后果、架构设计和实施步骤
type: project
originSessionId: dc3d8a5f-31f6-4654-8d40-edcafb8f915d
---
# Skills-Manage 软件库扩展方案

## 一、背景与目标

### 项目现状

**skills-manage** 是一个基于 Tauri v2 的桌面应用（React + Rust + SQLite），原始功能是管理 AI coding agent 的技能文件（SKILL.md）。

- **项目路径**：`C:\Users\Administrator\skills-manage`
- **运行端口**：`localhost:24200`
- **技术栈**：React 18 + TypeScript + Tailwind CSS 4 + shadcn/ui + Zustand + Tauri v2 + Rust + SQLx/SQLite
- **当前页面**：中央技能库、项目技能库（Discover）、技能市场（Marketplace）、技能集合（Collections）、平台视图、Obsidian Vault、设置

### 用户需求

用户希望在 skills-manage 中新增一个**"软件库"标签页**，用于整理和展示全机安装的软件清单，包括：
- 闭源/商业软件（通过注册表扫描）
- 开源/便携软件（通过常见目录扫描）
- 按用途分类（开发、AI、网络、系统工具等）

### 核心约束（用户明确要求）

1. **不要修改原有功能** — 原来的技能管理页面（中央技能库、平台视图、Discover、Marketplace、Collections）必须原样保留
2. **在侧边栏底部新增一个 type** — 软件库作为新的导航项，不替换任何现有导航项
3. **复用现有架构** — 利用 skills-manage 的 Tauri IPC + Zustand store + SQLite 的三层架构模式，新增软件库相关的命令、store 和页面

## 二、架构设计

### 新增文件清单

#### Rust 后端（src-tauri/src/）

| 文件 | 职责 |
|------|------|
| `commands/software.rs` | 新增 IPC 命令：扫描注册表软件、扫描便携软件、查询软件列表、分类管理 |
| `commands/mod.rs` | 添加 `pub mod software;` |
| `db.rs` | 新增 `Software` 数据结构和 `software` 表的 CREATE TABLE 语句 |
| `main.rs` | 注册新的 IPC 命令 |

#### 前端（src/）

| 文件 | 职责 |
|------|------|
| `pages/SoftwareLibraryView.tsx` | 软件库主页面，展示分类后的软件列表 |
| `stores/softwareStore.ts` | Zustand store，调用后端 IPC 命令 |
| `components/layout/Sidebar.tsx` | 在侧边栏底部添加"软件库"导航项（**只添加，不修改其他部分**） |
| `App.tsx` | 添加 `/software` 路由（**只添加一行 Route，不修改其他路由**） |
| `i18n/` | 添加软件库相关的中英文翻译 |

### 数据模型

```sql
CREATE TABLE IF NOT EXISTS software (
    id           TEXT PRIMARY KEY,
    name         TEXT NOT NULL,
    publisher    TEXT,
    version      TEXT,
    install_path TEXT,
    install_date TEXT,
    source_kind  TEXT NOT NULL DEFAULT 'registry',  -- registry / portable / scoop / winget
    category     TEXT NOT NULL DEFAULT 'uncategorized',  -- dev / ai / network / system / media / office / uncategorized
    is_open_source BOOLEAN NOT NULL DEFAULT 0,
    icon_path    TEXT,
    scanned_at   TEXT NOT NULL
);
```

### Rust IPC 命令设计

```rust
// commands/software.rs

#[tauri::command]
pub async fn scan_registry_software(pool: State<AppState>) -> Result<Vec<Software>, String>
// 扫描 Windows 注册表（HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\* 和 HKCU 同路径）

#[tauri::command]
pub async fn scan_portable_software(pool: State<AppState>) -> Result<Vec<Software>, String>
// 扫描常见便携软件目录（Program Files, scoop/apps, 用户目录等）

#[tauri::command]
pub async fn get_all_software(pool: State<AppState>) -> Result<Vec<Software>, String>
// 从 SQLite 查询所有已扫描的软件

#[tauri::command]
pub async fn get_software_by_category(category: String, pool: State<AppState>) -> Result<Vec<Software>, String>
// 按分类查询

#[tauri::command]
pub async fn update_software_category(id: String, category: String, pool: State<AppState>) -> Result<(), String>
// 手动修改软件分类

#[tauri::command]
pub async fn scan_all_software(pool: State<AppState>) -> Result<ScanResult, String>
// 一键全量扫描（注册表 + 便携），返回扫描统计
```

### 前端页面设计

**SoftwareLibraryView.tsx**：
- 顶部：扫描按钮 + 搜索框 + 分类筛选
- 主体：按分类分组的软件卡片列表（复用 shadcn/ui Card 组件风格）
- 每个软件卡片：图标 + 名称 + 版本 + 发布者 + 来源标签（注册表/便携/scoop/winget）+ 开源/闭源标签
- 支持手动修改分类（右键或编辑按钮）

### 侧边栏改动

在 `Sidebar.tsx` 的导航列表底部（"显示/隐藏空平台"按钮之前）添加：

```tsx
{/* Software Library */}
<NavItem
  label={t("sidebar.softwareLibrary")}
  isActive={pathname === "/software"}
  onClick={() => navigate("/software")}
  icon={<Package className="size-4" />}  // lucide-react 的 Package 图标
  expanded={expanded}
  count={totalSoftware}
/>
```

在 `App.tsx` 添加路由：

```tsx
<Route path="software" element={<SoftwareLibraryView />} />
```

## 三、实施步骤

### 第1步：Rust 后端 — 数据模型 + 扫描命令

1. 在 `db.rs` 添加 `Software` 结构体和 `software` 表的 CREATE TABLE
2. 创建 `commands/software.rs`，实现注册表扫描和便携软件扫描
3. 在 `commands/mod.rs` 添加 `pub mod software;`
4. 在 `main.rs` 注册新命令

**验证**：`cd src-tauri && cargo test` + `cargo clippy -- -D warnings`

### 第2步：前端 Store + 页面

1. 创建 `stores/softwareStore.ts`
2. 创建 `pages/SoftwareLibraryView.tsx`
3. 添加 i18n 翻译

**验证**：`pnpm typecheck` + `pnpm lint`

### 第3步：路由 + 侧边栏（最小改动）

1. `App.tsx` — 只添加一行 `<Route path="software" .../>`
2. `Sidebar.tsx` — 只在底部添加一个 `<NavItem />`

**验证**：`pnpm tauri dev` 打开应用，确认原有页面全部正常 + 新标签页可用

### 第4步：分类逻辑 + UI 优化

1. 实现自动分类（基于软件名称/发布者关键词匹配）
2. 软件卡片 UI 细化
3. 搜索和筛选功能

## 四、关键注意事项

1. **Windows 注册表扫描**：需要同时查 HKLM 和 HKCU 的 Uninstall 键，注意 32/64 位重定向（KEY_WOW64_32KEY vs KEY_WOW64_64KEY）
2. **便携软件扫描**：扫描 `C:\Program Files`、`C:\Program Files (x86)`、`%LOCALAPPDATA%\Programs`、`%USERPROFILE%\scoop\apps`、`%USERPROFILE%\AppData\Local` 等目录
3. **不要动原有代码**：所有改动都是"新增文件"或"在现有文件末尾/底部追加"，绝不修改或删除任何现有逻辑
4. **i18n**：所有用户可见文本必须走 i18n，中英双语
5. **Tauri 权限**：注册表扫描可能需要在 `src-tauri/capabilities/` 中添加相应权限声明

## 五、项目当前状态

- Git 状态：干净（main 分支，与 origin/main 同步，无实质改动）
- 上一个对话（cfbebe91）的改动**未持久化**到代码中
- 应用当前在 `localhost:24200` 运行中
- 原有功能完全完好，没有任何代码被修改
