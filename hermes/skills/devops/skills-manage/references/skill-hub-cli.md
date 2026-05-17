# skill-hub CLI 安装与踩坑记录

## 项目信息

- **仓库**: https://github.com/Backtthefuture/skillmanager
- **npm包名**: claude-skill-hub
- **版本**: 0.3.0
- **功能**: 跨平台 skill 管理命令行工具，支持扫描、同步 Hermes/Claude Code/OpenClaw 的 skills

## 关键踩坑：npm全局安装dist不完整

### 问题

`npm install -g claude-skill-hub` 安装的 v0.3.0 包 dist 目录不完整：

```
dist/server/
├── index.js          # 存在，import了sync.js
├── routes/
│   └── sync.js       # ❌ 缺失！
├── scanner/          # 存在
├── ...
```

运行时报错：
```
Error [ERR_MODULE_NOT_FOUND]: Cannot find module '.../claude-skill-hub/dist/server/routes/sync.js'
imported from '.../claude-skill-hub/dist/server/index.js'
```

### 根因

npm publish 时 dist 目录可能未完整包含，或 build 步骤遗漏了部分文件。

### 解决方案：从源码构建

```bash
# Linux端
cd /tmp && rm -rf skillmanager
git clone https://github.com/Backtthefuture/skillmanager.git
cd skillmanager
npm install
npm run build
npm install -g .

# 验证
skill-hub --version
skill-hub scan
```

```powershell
# Windows端
cd C:\Users\Administrator
Remove-Item -Recurse -Force skillmanager -ErrorAction SilentlyContinue
git clone https://github.com/Backtthefuture/skillmanager.git
cd skillmanager
npm install
npm run build
npm install -g .

# 验证
skill-hub --version
skill-hub scan
```

## skill-hub 命令

| 命令 | 说明 |
|------|------|
| `skill-hub scan` | 扫描所有平台的 skills 目录 |
| `skill-hub sync` | 跨平台同步 skills |
| `skill-hub --version` | 查看版本 |

## 安装位置

| 节点 | 路径 | 状态 |
|------|------|------|
| Linux 1号 | /home/simon/.npm-global/bin/skill-hub | ❌ npm安装版dist不完整，需源码重建 |
| Windows 3号 | C:\Users\Administrator\AppData\Roaming\npm\skill-hub.cmd | ❌ 同上 |

## 会话记录

- 2026-05-09 session 20260509_032014_81cb1c: 首次安装，发现npm包dist不完整问题
