# skills-manage 裸exe启动问题诊断（2026-05-10）

## 事件

用户双击Windows桌面上的skills-manage快捷方式，WebView2显示 `ERR_CONNECTION_REFUSED`（localhost拒绝连接）。

## 根因分析

### exe来源

`C:\Users\Administrator\skills-manage-v0.10.0\skills-manage.exe`（34,587,648字节）

这个exe是从 `C:\Users\Administrator\skills-manage\src-tauri\target\debug\skills-manage.exe` 直接拷贝的。它是 `cargo build` 的debug产物，**不是** `cargo tauri build` 的release产物。

### 为什么ERR_CONNECTION_REFUSED

Tauri v2的构建流程：
1. `cargo tauri build` → 先构建前端（vite build）→ 将 `frontendDist`（`../dist`）内容嵌入到Rust二进制中 → 编译Rust → 生成完整exe
2. `cargo build` → 只编译Rust代码 → **不嵌入前端资源** → exe运行时无法加载前端

裸exe运行时：
- 尝试从内嵌资源加载前端 → 失败（没有嵌入）
- WebView2显示错误页面（ERR_CONNECTION_REFUSED或空白页）
- 不会自动fallback到 `devUrl`（`http://localhost:24200`），除非设置了 `TAURI_DEV_SERVER_URL` 环境变量

### 验证方法

```bash
# 检查exe是否嵌入了前端资源
strings skills-manage.exe | grep -c "TAURI_DIST"
# 0 = 裸exe（cargo build）
# >0 = 正确构建（cargo tauri build）
```

## 修复过程

### 尝试1：直接启动exe（失败）

exe启动后WebView2显示ERR_CONNECTION_REFUSED，因为没有前端资源也没有dev server。

### 尝试2：启动vite dev server + exe（部分成功）

启动vite dev server在24200端口，然后启动exe。exe连接到24200（有ESTABLISHED连接），但数据库仍然是0条skills。

原因：exe虽然加载了前端页面，但Rust后端的扫描功能可能因为Session 0环境问题而失败。

### 尝试3：schtasks启动（PATH问题）

用schtasks在桌面会话中启动，但schtasks环境PATH不完整：
- cargo在 `D:\Users\Administrator\.cargo\bin\`（不是C盘！）
- pnpm在 `C:\Users\Administrator\AppData\Roaming\npm\` 和 `D:\Users\Administrator\AppData\Roaming\npm\`
- node在 `C:\Program Files\nodejs\`

**教训**：schtasks环境变量和用户桌面环境不同！必须在bat文件中显式设置PATH。

### 尝试4：cargo tauri dev（beforeDevCommand失败）

`cargo tauri dev` 会先执行 `beforeDevCommand`（`pnpm dev`），但在schtasks环境下pnpm找不到。

### 尝试5（成功）：分步启动

1. 先用schtasks + 完整PATH启动vite dev server（24200端口）
2. 再用schtasks + `TAURI_DEV_SERVER_URL=http://localhost:24200` + `cargo run` 启动

关键bat文件内容：
```bat
@echo off
set PATH=D:\Users\Administrator\.cargo\bin;C:\Users\Administrator\AppData\Roaming\npm;D:\Users\Administrator\AppData\Roaming\npm;E:\NodePackages;C:\Program Files\nodejs;%PATH%
set HOME=C:\Users\Administrator
set USERPROFILE=C:\Users\Administrator
set TAURI_DEV_SERVER_URL=http://localhost:24200
cd /d C:\Users\Administrator\skills-manage\src-tauri
D:\Users\Administrator\.cargo\bin\cargo.exe run --no-default-features
```

编译约1分钟（有debug缓存），启动后：
- skills-manage.exe 运行在 Session 1（桌面会话）
- 连接到24200端口的vite dev server
- 扫描成功：123个skills，24个detected agents（包括hermes 89个skills）

## Windows端关键路径

| 工具 | 路径 |
|------|------|
| cargo | `D:\Users\Administrator\.cargo\bin\cargo.exe` |
| rustc | `D:\Users\Administrator\.cargo\bin\rustc.exe` |
| node | `C:\Program Files\nodejs\node.exe` |
| pnpm | `C:\Users\Administrator\AppData\Roaming\npm\pnpm.cmd` 和 `D:\Users\Administrator\AppData\Roaming\npm\pnpm.cmd` |
| skills-manage源码 | `C:\Users\Administrator\skills-manage\` |
| skills-manage exe | `C:\Users\Administrator\skills-manage-v0.10.0\skills-manage.exe` |
| 数据库 | `C:\Users\Administrator\.skillsmanage\db.sqlite` |
| WebView2 | `C:\Program Files (x86)\Microsoft\EdgeWebView\Application\` (v148.0.3967.54) |

**注意**：USERPROFILE是 `C:\Users\Administrator`，但cargo/pnpm实际在D盘同名路径下！

## 永久修复方案

用 `cargo tauri build` 构建正式安装包，前端资源会嵌入exe，不再需要dev server：

```bash
cd C:\Users\Administrator\skills-manage
cargo tauri build
# 产物在 src-tauri\target\release\bundle\ 下
```

这需要较长时间编译（release模式），但一劳永逸。
