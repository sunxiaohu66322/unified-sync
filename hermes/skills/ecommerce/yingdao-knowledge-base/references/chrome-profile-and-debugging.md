# 影刀Chrome环境配置与调试

## Chrome Profile结构

3号机Chrome User Data路径: `D:\Users\Administrator\AppData\Local\Google\Chrome\User Data\`

| Profile | 文件数 | Secure Preferences | 状态 |
|---------|--------|--------------------|------|
| Default | 35 | ❌ 缺失 | 不可用 |
| Profile | 37 | ✅ | 可用 |
| Profile 1 | 40 | ✅ | 可用 |

**影刀验证Chrome Profile的机制**: 检查 `Secure Preferences` 文件是否存在。缺失则报错:
```
指定的用户标识无效,无profile或用户名匹配: <profile_name>
Code: 1394
```

**检查命令**:
```powershell
# 检查所有Chrome profiles的可用性
Get-ChildItem "D:\Users\Administrator\AppData\Local\Google\Chrome\User Data" -Directory | 
  Where-Object { $_.Name -match "^(Default|Profile)" } | ForEach-Object {
    $hasSP = Test-Path "$($_.FullName)\Secure Preferences"
    Write-Output "$($_.Name): Secure_Preferences=$hasSP"
}
```

## 影刀调试日志

### 日志路径
`D:\Users\Administrator\AppData\Local\ShadowBot\log\`

### 日志文件类型

| 文件 | 内容 |
|------|------|
| `YYYYMMDD.log` | 主日志：任务创建、引擎启动/退出、错误信息 |
| `YYYYMMDD.engine.log` | Python执行引擎：Chrome profile解析、脚本执行 |
| `YYYYMMDD.launcher.log` | 启动器：standalone模式启动记录 |
| `YYYYMMDD.provider.log` | UI自动化提供者日志 |
| `ShadowBotWer_YYYY-MM-DD.log` | 错误报告 |
| `cef_main.log` | CEF浏览器引擎日志 |

### 关键日志模式

**URI启动成功**:
```
launcher.log: "start as standalone"
launcher.log: "Start launch C:\Program Files\ShadowBot\shadowbot-6.0.30"
main.log: "new task appName: XXX, taskName: XXX, engine created"
main.log: "python engine started, pid:XXX"
main.log: "robot task XXX started"
```

**机器人执行失败**:
```
main.log: [ERROR] python process exit with stderr: Traceback (most recent call last): ...
main.log: "xbot engine exited, pid:XXX,exitCode:1"
main.log: "task exit appName:XXX, taskName:XXX"
```

**Chrome Profile错误**:
```
engine.log: "Resolving target profile for 'Default, ...'"
engine.log: "Target 'Default' is not a profile name, checking if it's a username..."
engine.log: "engine end pid:XXX"  ← 立即退出
```

**每30分钟的网络错误（正常现象）**:
```
main.log: [ERROR] WebService:/api/v1/ep/config/get, Forbidden
main.log: [WARN] Get App Publish Settings failed 当前网络异常
```
这是社区版尝试获取企业配置的定期请求，不影响机器人执行。

## 影刀数据库

### 路径
`D:\Users\Administrator\AppData\Local\ShadowBot\users\<userId>\`

### 文件
- `tasks.db3` — 任务执行记录（SQLite）
- `user.db3` — 用户数据、已开发应用列表（SQLite）
- `tasks.db3-shm`, `tasks.db3-wal` — WAL日志

### 查询已开发应用
```python
import sqlite3
conn = sqlite3.connect('user.db3')
cur = conn.cursor()
cur.execute("SELECT uuid, name, ownerName, description, createTime FROM development_apps")
for row in cur.fetchall():
    print(f"UUID: {row[0]}, Name: {row[1]}")
```

### 3号机用户账号
| 用户ID | 角色 |
|--------|------|
| 843226171037548546 | 当前登录用户 |
| 847222608621301762 | 有7个已开发机器人（抖店上货相关） |
| 55465977564797673 | 无数据 |
