# CDP直连登录模式（已验证 2026-05-07）

当BrowserClaw的ariaSnapshot超时或click_by_text不可用时，用CDP WebSocket直连操控页面。

## CDP直连引擎类

```python
import json, subprocess, websocket, time

class CDP:
    def __init__(self, port=9222):
        self.port = port; self.ws = None; self._id = 0
    
    def connect(self):
        r = subprocess.run(["curl", "-s", f"http://127.0.0.1:{self.port}/json"],
                          capture_output=True, text=True, timeout=5)
        pages = json.loads(r.stdout)
        ws_url = next((p["webSocketDebuggerUrl"] for p in pages 
                       if p.get("type") == "page"), None)
        if not ws_url: return False
        self.ws = websocket.create_connection(ws_url, timeout=30)
        return True
    
    def eval(self, js):
        self._id += 1
        self.ws.send(json.dumps({"id": self._id, "method": "Runtime.evaluate",
                                 "params": {"expression": js, "returnByValue": True}}))
        while True:
            resp = json.loads(self.ws.recv())
            if resp.get("id") == self._id:
                return resp.get("result", {}).get("result", {}).get("value")
    
    def close(self):
        if self.ws: self.ws.close()
```

## 抖店邮箱登录完整流程

```python
cdp = CDP()
cdp.connect()

# 1. 切换邮箱登录（generic div无ARIA role，snapshot盲区）
cdp.eval("""(function() {
    var all = document.querySelectorAll('div');
    for (var i = 0; i < all.length; i++) {
        if (all[i].textContent.trim() === '邮箱登录' && all[i].children.length === 0) {
            all[i].click();
            return 'clicked';
        }
    }
    return 'not found';
})()""")
time.sleep(1.5)

# 2. 填写邮箱（React nativeSetter确保受控组件更新）
cdp.eval("""(function() {
    var inp = document.querySelector('input[name="email"]');
    if (!inp) return 'email input not found';
    var nativeSetter = Object.getOwnPropertyDescriptor(
        window.HTMLInputElement.prototype, 'value').set;
    nativeSetter.call(inp, 'EMAIL_HERE');
    inp.dispatchEvent(new Event('input', {bubbles: true}));
    inp.dispatchEvent(new Event('change', {bubbles: true}));
    return 'filled: ' + inp.value;
})()""")

# 3. 填写密码
cdp.eval("""(function() {
    var inp = document.querySelector('input[type="password"]');
    if (!inp) return 'password input not found';
    var nativeSetter = Object.getOwnPropertyDescriptor(
        window.HTMLInputElement.prototype, 'value').set;
    nativeSetter.call(inp, 'PASSWORD_HERE');
    inp.dispatchEvent(new Event('input', {bubbles: true}));
    inp.dispatchEvent(new Event('change', {bubbles: true}));
    return 'filled password';
})()""")

# 4. 勾选协议
cdp.eval("""(function() {
    var cb = document.querySelector('input[type="checkbox"]');
    if (!cb) return 'checkbox not found';
    if (!cb.checked) cb.click();
    return 'checked=' + cb.checked;
})()""")

# 5. 点击登录
cdp.eval("""(function() {
    var btn = document.querySelector('button.account-center-action-button');
    if (!btn) return 'button not found';
    if (btn.disabled) return 'button disabled!';
    btn.click();
    return 'login clicked';
})()""")

time.sleep(5)

# 6. 验证登录结果
result = cdp.eval("JSON.stringify({url: window.location.href, title: document.title})")
cdp.close()
```

## 关键注意事项

1. **JS中的`&&`在Python f-string中会报错** — 用var+for循环替代，或用三引号字符串
2. **React受控组件必须用nativeSetter** — 直接设`inp.value`不会触发React状态更新
3. **每次evaluate约0.3-1秒** — 比ariaSnapshot快得多
4. **页面变化后不需要重新snapshot** — CDP直连不依赖ref
5. **`--remote-allow-origins=*`必须** — 否则WebSocket连接返回403 Forbidden

## 何时用CDP直连 vs BrowserClaw

| 场景 | 选择 | 原因 |
|------|------|------|
| ariaSnapshot超时 | CDP直连 | 抖店登录页5s硬编码超时 |
| 无ARIA role的交互div | CDP直连 | snapshot看不到 |
| 正常按钮/输入框操作 | BrowserClaw | 省token，更安全 |
| 需要复杂DOM查询 | CDP直连 | JS灵活性强 |
| 批量数据提取 | CDP直连 | 速度快 |
