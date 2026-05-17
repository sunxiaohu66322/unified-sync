# 豆包网页端页面结构（2026-05-11 更新）

## 聊天页面关键元素

### 输入框（2026-05-11更新）
- **DOM**: `textarea.semi-input-textarea` (Semi Design组件，**不是contenteditable div**)
- class: `semi-input-textarea semi-input-textarea-autosize`
- placeholder="发消息..."
- 位于页面底部居中
- React受控组件：用`Input.insertText`填充，不要用JS赋值

### AI回复容器（2026-05-11更新）

- **class**: `container-P2rR72 flow-markdown-body theme-samantha`
- **选择器**: `[class*="flow-markdown-body"]` 或 `[class*="markdown"]`
- ⚠️ **不是`.markdown-body`！** 豆包用`flow-markdown-body`，用`.markdown-body`找不到

### AI回复完成判定（2026-05-11更新）

**方案A（推荐）**: markdown-body数量增加 + 文本长度稳定6秒
```javascript
var bodies = document.querySelectorAll('[class*="flow-markdown-body"],[class*="markdown-body"]');
var len = bodies.length > 0 ? bodies[bodies.length-1].textContent.length : 0;
// bodies > initialBodies && lastLen稳定6秒 → 回复完成
```

**方案B（旧，BrowserClaw snapshot模式）**: 检测操作栏按钮
- 容器class: `message-action-bar-*` + `message-action-button-main`
- 8个24x24按钮（2026-05-11实测8个，不是6个！），全部无title/aria-label
- 复制按钮=第一个button（位置最左）
- ⚠️ 操作栏可能在回复完成后才渲染，也可能需要hover才出现

**方案C（辅助）**: "聊聊新话题" 分隔线出现 → 对话闭环
- SPAN标签，class含 `text-dbx-neutral-400`

### 剪贴板写入（2026-05-11更新）

**⚠️ 不要点击页面复制按钮！** CDP鼠标点击复制按钮无法触发豆包的复制逻辑（需要user activation）。

**正确方案**: DOM提取文本 + PowerShell写入剪贴板
```javascript
// 1. DOM提取
const text = bodies[bodies.length-1].textContent;
// 2. PowerShell写入
execSync(`powershell -Command "Set-Clipboard -Value '${escaped}'"`);
```

### 登录态检测

```javascript
// CDP直连方式（Node.js）
const hasTextarea = await evaluate(`document.querySelector('textarea.semi-input-textarea') !== null`);
const logged_in = hasTextarea;
```

```python
# BrowserClaw snapshot方式
snap = bc.snapshot()
refs = snap.get('refs', {})
has_chat = any('发消息' in info.get('name','') for info in refs.values() if info.get('role','').lower()=='textbox')
has_login = any('登录' in info.get('name','') for info in refs.values() if info.get('role','').lower()=='button')
logged_in = has_chat and not has_login
```

## 登录页面结构

- 登录按钮: role=button, name="登录"
- 手机号输入框: role=textbox, name="请输入手机号"
- 下一步按钮: role=button, name="下一步"
- 同意协议: role=checkbox, name含"同意"

**⚠️ 不要用"抖音一键登录"！豆包是豆包，抖音是抖音。**

## 常驻Chrome配置

- CDP端口: 9222
- User Data目录: `C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\doubao_profile`
- Cookie备份: `D:\SimonApp\douyin-downloader\doubao_cookies.json`
- 响铃脚本: `C:\Users\Administrator\play_alarm_loud.ps1`
- 启动脚本: `C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\start_doubao_chrome.bat`
- 计划任务: `StartDoubaoChrome` (schtasks /IT)

## 静默操作要求

- 平时浏览器在后台，不抢焦点
- CDP操作（click/type/fill）是程序化的，不移动系统鼠标
- 只有需要登录时才响铃+弹到前台
- 登录完成后回到后台

## 轻量CDP客户端 vs BrowserClaw Bridge

| 维度 | doubao_client.js (CDP直连) | BrowserClaw Bridge |
|------|---------------------------|-------------------|
| 依赖 | Node.js内置WebSocket | BrowserClaw npm包 |
| 后台运行 | ✅ 不抢焦点 | ✅ 不抢焦点 |
| 剪贴板 | DOM提取+PS Set-Clipboard | 点击复制按钮 |
| 回复判定 | markdown-body数量+长度稳定 | action-bar按钮数 |
| 适用场景 | 轻量后台交互 | 复杂页面操作 |
| Windows兼容 | ✅ Node.js完美 | ⚠️ Python WS卡死 |

**结论**: 豆包简单交互用doubao_client.js，复杂页面操作用BrowserClaw Bridge。
