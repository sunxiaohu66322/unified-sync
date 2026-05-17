# 豆包轻量CDP客户端 v3 (2026-05-11 实测)

## 概述

纯Node.js + CDP直连方案，不依赖BrowserClaw Bridge/Puppeteer/Python。
后台运行，不抢焦点，不移动系统鼠标。

## 部署位置

- **脚本**: `C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\doubao_client.js`
- **Chrome启动**: `C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\start_doubao_chrome.bat`
- **计划任务**: `StartDoubaoChrome` (schtasks /IT)
- **CDP端口**: 9222

## CLI用法

```bash
# 检查状态
node doubao_client.js status

# 发消息（在当前对话）
node doubao_client.js ask <链接> <提示词> [超时秒] [输出文件] [--new]

# 完整示例
node doubao_client.js ask https://v.douyin.com/cqb-TRMcJWs/ "请分析这个抖音视频的内容" 120 "C:\output.txt" --new
```

## 核心流程

1. **连接CDP**: Node.js内置WebSocket连接Chrome CDP
2. **填入消息**: `Input.insertText` (React受控组件友好)
3. **发送**: `Input.dispatchKeyEvent` Enter键
4. **等待回复**: 轮询`[class*="flow-markdown-body"]`元素数量+文本长度稳定6秒
5. **提取文本**: DOM `textContent` 直接提取
6. **写入剪贴板**: PowerShell `Set-Clipboard`

## 关键DOM结构（2026-05-11实测）

| 元素 | 选择器 | 说明 |
|------|--------|------|
| 输入框 | `textarea.semi-input-textarea` | Semi Design组件，placeholder="发消息..." |
| AI回复 | `[class*="flow-markdown-body"]` | class含`flow-markdown-body`，不是`.markdown-body`！ |
| 操作按钮 | markdown-body父元素内的`button` | 8个按钮，无title/aria-label |
| 历史对话 | `[class*="chat-item"]` | 左侧对话列表 |

## 回复完成判定

**方案A（推荐）**: markdown-body数量增加 + 文本长度稳定6秒
```javascript
const info = await evaluate(`(function(){
    var bodies = document.querySelectorAll('[class*="flow-markdown-body"],[class*="markdown-body"]');
    var len = bodies.length > 0 ? bodies[bodies.length-1].textContent.length : 0;
    return {bodies:bodies.length, lastLen:len};
})()`);
// bodies > initialBodies && lastLen稳定6秒 → 回复完成
```

**方案B（辅助）**: "聊聊新话题"出现
```javascript
var newTopic = document.querySelectorAll('[class*="new-topic"],[class*="newTopic"],[class*="new_topic"]').length;
```

## 剪贴板写入

**不要依赖页面复制按钮！** CDP鼠标点击复制按钮无法触发豆包的复制逻辑。

**正确方案**: DOM提取文本 + PowerShell写入剪贴板
```javascript
// 1. 从DOM提取文本
const replyText = await evaluate(`(function(){
    var bodies = document.querySelectorAll('[class*="flow-markdown-body"],[class*="markdown-body"]');
    return bodies.length > 0 ? bodies[bodies.length-1].textContent : '';
})()`);

// 2. PowerShell写入剪贴板
const escaped = text.replace(/'/g, "''").replace(/\r/g, '').replace(/\n/g, "`n");
execSync(`powershell -Command "Set-Clipboard -Value '${escaped}'"`, { timeout: 5000 });
```

## CDP WebSocket核心代码模式

```javascript
class DoubaoCDP {
    constructor() {
        this.socket = null;
        this.msgId = 0;
        this.pending = new Map();
    }
    
    async connect() {
        const resp = await fetch('http://127.0.0.1:9222/json');
        const pages = await resp.json();
        const page = pages.find(p => p.type === 'page');
        this.socket = new WebSocket(page.webSocketDebuggerUrl);
        this.socket.onmessage = (event) => {
            const msg = JSON.parse(event.data);
            if (msg.id && this.pending.has(msg.id)) {
                this.pending.get(msg.id)(msg);
                this.pending.delete(msg.id);
            }
        };
        await new Promise(r => { this.socket.onopen = r; });
        return page.url;
    }
    
    async send(method, params = {}) {
        return new Promise((resolve, reject) => {
            const id = ++this.msgId;
            const timer = setTimeout(() => { this.pending.delete(id); reject(new Error('CDP timeout')); }, 10000);
            this.pending.set(id, (msg) => { clearTimeout(timer); resolve(msg); });
            this.socket.send(JSON.stringify({ id, method, params }));
        });
    }
    
    async evaluate(js) {
        const r = await this.send('Runtime.evaluate', { expression: js, returnByValue: true });
        return r.result?.result?.value;
    }
    
    close() { try { this.socket.close(); } catch(e) {} }
}
```

## 消息发送（React受控组件）

```javascript
// 1. 聚焦textarea
await evaluate(`document.querySelector('textarea.semi-input-textarea')?.focus()`);
await sleep(200);

// 2. 清空（Ctrl+A + Backspace）
await send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'a', code: 'KeyA', modifiers: 2 });
await send('Input.dispatchKeyEvent', { type: 'keyUp', key: 'a', code: 'KeyA', modifiers: 2 });
await sleep(100);
await send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Backspace', code: 'Backspace' });
await send('Input.dispatchKeyEvent', { type: 'keyUp', key: 'Backspace', code: 'Backspace' });
await sleep(200);

// 3. 插入文本（React友好）
await send('Input.insertText', { text: message });
await sleep(500);

// 4. 发送（Enter）
await send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13 });
await send('Input.dispatchKeyEvent', { type: 'keyUp', key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13 });
```

## 踩坑记录

### 1. Python websocket-client在Windows CDP上会卡死

Python的`websocket-client`库连接Chrome CDP后，`recv()`经常拿不到数据或超时。
Node.js内置WebSocket（Node 25+）完美工作，事件分拣干净利落。

**结论**: Windows上的CDP自动化用Node.js，不用Python。

### 2. CDP WebSocket残留session导致新连接超时

多次测试脚本的WebSocket连接没有正确关闭，导致CDP session被污染。
新连接后`recv()`完全拿不到数据，即使发送`Runtime.evaluate`也收不到响应。

**修复**: 重启Chrome清理残留session。
**预防**: 确保脚本结束时正确关闭WebSocket连接（try/finally）。

### 3. 豆包CSS类名是`flow-markdown-body`不是`.markdown-body`

豆包的AI回复容器class是`container-P2rR72 flow-markdown-body theme-samantha`，
用`.markdown-body`选择器找不到！必须用`[class*="flow-markdown-body"]`或`[class*="markdown"]`。

### 4. 豆包输入框是textarea不是contenteditable div

Semi Design的textarea组件，选择器是`textarea.semi-input-textarea`。
用`Input.insertText`填充+Enter发送最可靠，JS赋值+dispatchEvent也能清空但发送不可靠。

### 5. 复制按钮点击无效

CDP的`Input.dispatchMouseEvent`点击豆包的复制按钮，虽然按钮被点击了，
但剪贴板内容不变。可能是豆包的复制逻辑依赖`navigator.clipboard.writeText()`
需要用户手势（user activation），CDP鼠标事件不满足条件。

**解决方案**: 直接从DOM提取文本，用PowerShell `Set-Clipboard`写入剪贴板。

### 6. 新建对话

`window.location.href = 'https://www.doubao.com/chat/'` 会创建新对话。
但页面可能还在旧URL（React SPA路由），需要等3秒让页面加载完成。
