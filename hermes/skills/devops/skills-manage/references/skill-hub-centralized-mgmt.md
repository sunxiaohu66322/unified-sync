# Skill Hub 集中管理调试记录

## 日期：2026-05-09

## 修复的3个关键Bug

### Bug 1: 远程扫描死循环

**文件**: `dist/server/scanner/remote.js` 第35行

**问题**: `fetchRemoteSkills()` 调用远程节点的 `/api/scan`，触发远程节点的 `fullScan()`，远程又扫描回来 → 死循环超时。

**调用链**:
```
Linux /api/scan
  → fullScan()
    → fetchRemoteSkills(windows)
      → HTTP GET http://192.168.0.107:3456/api/scan
        → Windows fullScan()
          → fetchRemoteSkills(linux)
            → HTTP GET http://192.168.0.194:3457/api/scan
              → Linux fullScan() → ... (死循环)
```

**修复**: `/api/scan` → `/api/skills`（返回缓存结果，不触发新扫描）

**验证**: 修复后Linux端返回 `byNode: {'linux': 106, 'windows': 36}`

### Bug 2: 本地skills节点标记错误

**文件**: `dist/server/scanner/discovery.js` 第147行

**问题**: `scanSkillDir()` 硬编码 `node: 'linux'`，但 `fullScan()` 的覆盖逻辑是 `if (!s.node) s.node = localNodeId`。因为node已有值，条件不成立，Windows端本地skills全被标为linux。

**修复**: `node: 'linux'` → `node: ''`（空值让fullScan正确覆盖）

**验证**: 修复后Windows端返回 `byNode: {'windows': 36, 'linux': 106}`

### Bug 3: Windows nodes.json BOM

**问题**: PowerShell `Set-Content` 和 Windows Node.js `writeFileSync` 写UTF-8 with BOM（`EF BB BF`），导致 `JSON.parse` 失败，代码fallback到默认配置（local=linux）。

**诊断**: 用Node.js检查文件前3字节：
```javascript
const buf = fs.readFileSync(path); console.log(buf.slice(0,3).toString('hex'));
// BOM: efbbbf, 正确: 7b0a20 (即 `{` + 换行)
```

**修复**: 从Linux端创建无BOM的nodes.json，SCP传到Windows。

## nftables规则持久化

3457端口在nftables中的规则重启后丢失。修复：

```bash
# 添加规则
sudo nft add element inet port_guard allowed_ports { 3457 }

# 持久化
sudo nft list ruleset > /etc/nftables.conf
sudo systemctl enable nftables.service
```

## 部署功能验证

### 单个部署
```bash
curl -X POST "http://192.168.0.194:3457/api/deploy" \
  -H "Content-Type: application/json" \
  -d '{"skillName":"gsd-add-phase","skillPath":"/home/simon/.claude/skills/gsd-add-phase","targetNodeId":"windows","targetAgent":"claude-code"}'
# 返回: {"ok":true,"method":"http","remoteResult":"...filesWritten:1..."}
```

### 批量部署
```bash
curl -X POST "http://192.168.0.194:3457/api/deploy/batch" \
  -H "Content-Type: application/json" \
  -d '{"deploys":[...]}'
# 返回: {"ok":true,"results":[...]}
```

### 部署机制
1. 先尝试HTTP: POST到远程节点的 `/api/skills/install-remote`
2. HTTP失败(404/连接失败) → 回退SSH: 本地zip → SFTP上传 → 远程解压

## Windows端nodes.json内容

```json
{
  "nodes": [
    {"id": "windows", "type": "local", "url": "http://localhost:3456"},
    {"id": "linux", "type": "remote", "url": "http://192.168.0.194:3457", "sshHost": "192.168.0.194", "sshUser": "simon"}
  ]
}
```

路径: `C:\Users\Administrator\.config\skill-hub\nodes.json`

## Linux端nodes配置

Linux端没有nodes.json文件，使用代码默认配置（`dist/server/nodes/config.js`的`getDefaultNodesConfig()`），默认local=linux，remote=windows。
