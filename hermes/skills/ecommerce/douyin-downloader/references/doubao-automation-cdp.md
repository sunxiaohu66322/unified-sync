# 豆包浏览器自动化 — CDP直连方式（v4, 2026-05-07 更新）

## 架构

```
1号Linux → SSH → 3号Python脚本 → websocket CDP直连 → Chrome(9222端口,已登录Profile)
```

**BrowserClaw Bridge不可用** — 独立Chromium无登录态，无法分析视频。

## 已部署脚本

`C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\doubao_auto.py` (v4)

### CLI用法

```bash
# 检查登录状态
python doubao_auto.py --check

# 发送消息并等待回复
python doubao_auto.py --chat "请分析这个视频\nhttps://v.douyin.com/xxx" --new-chat --timeout 180

# 仅发送（不等回复）
python doubao_auto.py --send "你好"

# 获取最后一条回复
python doubao_auto.py --last-reply

# 截图
python doubao_auto.py --screenshot

# 等待登录（带响铃）
python doubao_auto.py --wait-login
```

### Python API

```python
import sys
sys.path.insert(0, r'C:\Users\Administrator\AppData\Roaming\DouDianBrowsers')
from doubao_auto import chat, connect, disconnect, check_login, send_message, wait_for_reply

# 完整流程
reply = chat("请分析这个视频\nhttps://v.douyin.com/xxx", timeout=180, new_chat=True)

# 分步操作
cdp = connect()
if check_login(cdp) == 'LOGGED_IN':
    send_message(cdp, "你好", new_chat=True)
    reply = wait_for_reply(cdp, timeout=300)
disconnect(cdp)
```

## Chrome启动

### 关键：必须在Session 1（交互桌面）启动！

```bash
# schtasks /IT 在Console会话启动（主人能看到窗口）
schtasks /create /tn LaunchChromeCDP /tr "\"C:\Program Files\Google\Chrome\Application\chrome.exe\" --remote-debugging-port=9222 --remote-allow-origins=* --user-data-dir=\"D:\SimonApp\douyin-downloader\chrome-profile\" https://www.doubao.com/" /sc once /st 00:00 /ru Administrator /it /f
schtasks /run /tn LaunchChromeCDP
```

**不加/IT → Chrome跑在Session 0（Services），主人看不到窗口！**

### Chrome启动参数

```
--remote-debugging-port=9222    CDP端口
--remote-allow-origins=*        允许WebSocket连接（不加则403）
--user-data-dir=<Profile>       已登录豆包的Profile目录
```

## 豆包DOM结构（实测2026-05-07, Chrome 147）

### 输入框

豆包用 **contenteditable div**，不是textarea！

```html
<div contenteditable="true" placeholder="发消息...">...</div>
```

**输入方式**：必须用 `document.execCommand('insertText')`，不能用 `el.value =`：

```javascript
var el = document.querySelector('[contenteditable="true"]');
el.focus();
document.execCommand('selectAll', false, null);
document.execCommand('delete', false, null);
document.execCommand('insertText', false, '消息内容');
```

**发送**：模拟Enter键事件

```javascript
el.dispatchEvent(new KeyboardEvent('keydown', {
    key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true
}));
```

### AI回复

回复渲染在 `[class*="markdown-body"]` 元素中：

```javascript
// 取最后一个可见的markdown-body
var mds = document.querySelectorAll('[class*="markdown-body"]');
for (var i = mds.length - 1; i >= 0; i--) {
    var rect = mds[i].getBoundingClientRect();
    if (rect.width > 0 && (rect.height > 0 || Math.abs(rect.y) < 50000)) {
        return mds[i].innerText;  // 这就是AI回复
    }
}
```

**注意**：聊天历史中有多条回复（多个markdown-body），必须取最后一个。y坐标可能为负（滚出视口上方），但rect.width > 0仍表示可见。

### 回复完成检测

`[class*="message-action-bar"]` 出现且可见 = 回复完成。有8个按钮（复制、朗读、点赞、点踩、分享、重新生成等）。

```javascript
var bars = document.querySelectorAll('[class*="message-action-bar"]');
for (var i = bars.length - 1; i >= 0; i--) {
    var rect = bars[i].getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) return 'complete';
}
```

### 登录状态检测

```javascript
// 检查登录按钮
var btns = document.querySelectorAll('button');
for (var i = 0; i < btns.length; i++) {
    if (btns[i].innerText.trim() === '登录') return 'NOT_LOGGED_IN';
}
// 检查输入框（有输入框=已登录）
var input = document.querySelector('[contenteditable="true"]');
return input ? 'LOGGED_IN' : 'UNKNOWN';
```

## 关键陷阱

### 1. CDP僵尸连接（最危险！）

**点击复制按钮后CDP WebSocket会卡死**，导致后续所有命令超时。

- 原因：复制按钮点击触发页面DOM变化，可能导致CDP连接断开
- 表现：`Runtime.evaluate` 发送后recv永远超时
- 解决：**不要用复制按钮！** 用evaluate直接提取markdown-body的innerText
- 如果CDP已卡死：必须重启Chrome（`taskkill /im chrome.exe /f`），但会丢失登录态

### 2. ensure_chrome不应自动重启Chrome

重启Chrome = 丢失豆包登录态 = 需要主人重新扫码。

正确策略：
- Chrome没运行 → 启动
- CDP WebSocket卡住 → **只警告，不重启**。提示主人手动处理
- 让主人决定是否重启

### 3. Chrome Session问题

| 启动方式 | Session | 主人可见 | CDP可用 |
|----------|---------|---------|---------|
| schtasks（无/IT） | Session 0 (Services) | ❌ 不可见 | ✅ 可用 |
| schtasks /IT | Session 1 (Console) | ✅ 可见 | ✅ 可用 |
| SSH直接启动 | Session 0 | ❌ 不可见 | ✅ 可用 |

**登录豆包时必须用/IT**，否则主人看不到Chrome窗口，无法扫码。

### 4. f-string中不能有反斜杠

Python 3.11的f-string表达式内不能包含`\n`、`\\`等反斜杠。必须提前处理：

```python
# 错误
f"el.value = '{text.replace("'", "\\'")}'"  # SyntaxError

# 正确
message_js = text.replace("\\", "\\\\").replace("'", "\\'").replace("\n", "\\n")
js_code = "el.value = '%s'" % message_js
```

### 5. websocket-client超时设置

```python
ws = websocket.create_connection(url, timeout=30, skip_utf8_validation=True)
ws.settimeout(15)  # 每次recv的超时
```

`skip_utf8_validation=True` 可以提升性能，避免中文内容触发验证错误。

## 测试记录

### 2026-05-07 成功测试

- 发送抖音视频链接 → 豆包返回9991字符完整逐字稿
- 包含时间戳分段、标题、时长等结构化内容
- Chrome在Session 0运行，Python通过SSH执行，CDP连接正常
- evaluate提取markdown-body成功

### 2026-05-07 失败案例

- 视频链接 `https://www.douyin.com/video/7492088975945248035` → 豆包回复"非公开视频无法解析"
- 说明豆包能识别视频但受隐私限制，不是自动化问题
