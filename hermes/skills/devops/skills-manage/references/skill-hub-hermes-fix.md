# Hermes Agent注册缺失 — 两层修复（2026-05-09）

## 问题症状

skills-manage 桌面应用的 **Agent类型筛选下拉框** 只有：
- Claude Code
- Codex
- OpenClaw

**完全没有 Hermes**，即使后端API返回了 Hermes skills。

## 根因：两层独立的 Agent 注册机制

skill-hub 的 agent 注册在 **两个独立的地方**，必须同时修改：

| 层 | 文件 | 作用 |
|---|---|---|
| **后端注册** | `dist/server/scanner/agents.js` | 控制扫描哪些skills目录、API统计 `byAgent` 是否出现该agent |
| **前端下拉** | `dist/web/assets/index-*.js` | 控制UI里Agent类型下拉框显示哪些选项（硬编码的 `F0` 对象 + `Bx` 数组） |

只改后端 `agents.js`，API能返回 Hermes skills（`byAgent.hermes: 44`），但前端下拉框根本不认识 Hermes，仍然不显示。

## 修复步骤

### Step 1 — 修改后端 `agents.js`

在两端的 `agents.js` 中 openclaw 定义之后插入 hermes 条目：

```bash
# Linux端
sed -i '/id: .openclaw./,/^    },/ { /^    },/ a\
    {\
        id: '\''hermes'\'',\
        name: '\''Hermes'\'',\
        icon: '\''🤠'\'',\
        globalPaths: ['\''.hermes/skills'\''],\
        projectPaths: [],\
    },\
}' /home/simon/.npm-global/lib/node_modules/claude-skill-hub/dist/server/scanner/agents.js

# Windows端：用Python脚本（避免PowerShell BOM问题）
```

### Step 2 — 修改前端打包JS

文件名格式：`dist/web/assets/index-[hash].js`（hash因构建而异，当前是 `index-C7XcKq9h.js`）

**需要改两个地方：**

① `F0` 对象（agent元数据映射）：
```
# 搜索目标
openclaw:{id:"openclaw",name:"OpenClaw",icon:"🦀",color:ae.red},universal
# 替换为
openclaw:{id:"openclaw",name:"OpenClaw",icon:"🦀",color:ae.red},hermes:{id:"hermes",name:"Hermes",icon:"🤠",color:ae.lime},universal
```

② `Bx` 数组（排序顺序）：
```
# 搜索目标
"openclaw","openhands"
# 替换为
"openclaw","hermes","openhands"
```

### Windows端前端JS修改方法

永远不要用PowerShell/Node.js写Windows端JSON或JS文件！用Linux做中转：

```bash
# 1. 下载（SCP）
scp Administrator@192.168.0.107:"C:/Users/Administrator/AppData/Roaming/npm/node_modules/claude-skill-hub/dist/web/assets/index-C7XcKq9h.js" /tmp/skills-hub-win.js

# 2. 修改（Python）
python3 -c "
with open('/tmp/skills-hub-win.js') as f:
    content = f.read()
content = content.replace(
    'openclaw:{id:\"openclaw\",name:\"OpenClaw\",icon:\"🦀\",color:ae.red},universal',
    'openclaw:{id:\"openclaw\",name:\"OpenClaw\",icon:\"🦀\",color:ae.red},hermes:{id:\"hermes\",name:\"Hermes\",icon:\"🤠\",color:ae.lime},universal'
)
content = content.replace('\"openclaw\",\"openhands\"', '\"openclaw\",\"hermes\",\"openhands\"')
with open('/tmp/skills-hub-win.js', 'w') as f:
    f.write(content)
print('OK')
"

# 3. 上传
scp /tmp/skills-hub-win.js Administrator@192.168.0.107:"C:/Users/Administrator/AppData/Roaming/npm/node_modules/claude-skill-hub/dist/web/assets/index-C7XcKq9h.js"
```

### Step 3 — 重启两端 skill-hub

```bash
# Linux
sudo systemctl restart skill-hub

# Windows（通过SSH）
ssh administrator@192.168.0.107 "taskkill /F /IM node.exe 2>nul; ping -n 2 127.0.0.1 >nul; cmd /c C:\Users\Administrator\start-skill-hub.bat"
sleep 3
curl -s http://192.168.0.107:3456/api/health
```

## 验证

```bash
# 1. 后端API验证
curl -s http://192.168.0.107:3456/api/skills | python3 -c "
import sys,json; d=json.load(sys.stdin)
byAgent = d['stats'].get('byAgent', {})
print('byAgent:', byAgent)
assert 'hermes' in byAgent, 'Hermes not in byAgent!'
print('✓ Hermes in API')
"

# 2. 前端JS验证
grep 'hermes:{id:"hermes"' /home/simon/.npm-global/lib/node_modules/claude-skill-hub/dist/web/assets/index-C7XcKq9h.js
grep -c '"hermes"' /home/simon/.npm-global/lib/node_modules/claude-skill-hub/dist/web/assets/index-C7XcKq9h.js  # 应输出 2
```

## ⚠️ skill-hub 更新会被覆盖

因为改的是 `node_modules/dist/` 构建产物，`npm update` 会覆盖所有三处修改（`agents.js` + 前端 `F0` + 前端 `Bx`）。

**每次更新 skill-hub 后需要重新应用以上三步。**

## 会话记录

- 2026-05-09 session 20260509: 主人问"AGENT类型还是这些"——发现只改了后端没改前端，补上完整两层修复流程
