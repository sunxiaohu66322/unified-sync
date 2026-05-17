# 1号Linux CDP + Scrapling Selector 爬取模式

## 架构

```
1号Linux Chrome (CDP 9222)
    ↓ websocket
Python脚本 (websocket-client)
    ↓ CDP commands
获取渲染后HTML
    ↓
Scrapling Selector (解析正文)
    ↓
保存为MD文件
```

## 为什么不用Scrapling自带的浏览器模式

| 模式 | 问题 |
|------|------|
| DynamicFetcher + cdp_url | 报错"Cannot create context with connected browser"，不能连接已有Chrome |
| DynamicFetcher 独立启动 | 走系统代理（http_proxy），国内站访问失败 |
| StealthyFetcher | SPA页面返回空内容或重定向到首页 |
| Fetcher (纯HTTP) | SPA页面返回空壳HTML，无JS渲染内容 |

**结论：CDP websocket直连 + Scrapling Selector纯解析 是唯一可靠组合。**

## Chrome CDP启动

```bash
# 启动Chrome（PAC代理避免国内站走代理）
DISPLAY=:1 XAUTHORITY=/home/simon/.Xauthority bash /tmp/start_chrome_cdp.sh

# 验证CDP可用
curl -s http://127.0.0.1:9222/json | python3 -c "import sys,json; print(json.load(sys.stdin)[0]['title'])"
```

## CDP连接代码模板

```python
import json, time
import websocket
from urllib.request import urlopen

class CDPClient:
    def __init__(self, port=9222):
        resp = urlopen(f'http://127.0.0.1:{port}/json')
        pages = json.loads(resp.read())
        ws_url = [p for p in pages if p['type'] == 'page'][0]['webSocketDebuggerUrl']
        self.ws = websocket.create_connection(ws_url)
        self._mid = 1

    def call(self, method, params=None, timeout=30):
        msg = {"id": self._mid, "method": method}
        if params:
            msg["params"] = params
        self.ws.send(json.dumps(msg))
        cid = self._mid
        self._mid += 1
        deadline = time.time() + timeout
        while time.time() < deadline:
            result = json.loads(self.ws.recv())
            if result.get('id') == cid:
                return result
        return {"error": "timeout"}

    def navigate(self, url, wait=5):
        self.call("Page.navigate", {"url": url})
        time.sleep(wait)

    def evaluate(self, js, timeout=15):
        r = self.call("Runtime.evaluate", {
            "expression": js,
            "returnByValue": True,
            "timeout": timeout * 1000,
        })
        return r.get('result', {}).get('result', {}).get('value', '')

    def get_html(self):
        return self.evaluate("document.documentElement.outerHTML")

    def close(self):
        self.ws.close()
```

## Scrapling Selector解析模板

```python
from scrapling import Selector

def parse_article(html):
    doc = Selector(html)
    
    # 提取标题
    title = ''
    for selector in ['h1', '[class*="article-title"]', '[class*="title"]']:
        el = doc.css_first(selector)
        if el:
            title = el.text(strip=True)
            break
    
    # 提取正文（按优先级尝试多个选择器）
    content = ''
    for selector in [
        '[class*="article-content"]',
        '[class*="rich-text"]',
        'article',
        '[class*="content-detail"]',
        '[class*="detail-content"]',
    ]:
        el = doc.css_first(selector)
        if el:
            content = el.text(separator='\n')
            if len(content) > 30:
                break
    
    return {'title': title, 'content': content}
```

## 滚动收集文章链接

学习中心是SPA，文章列表需要滚动加载：

```python
def scroll_and_collect(cdp, url, max_scrolls=30):
    cdp.navigate(url, wait=6)
    all_links = []
    seen_ids = set()
    
    for i in range(max_scrolls):
        val = cdp.evaluate("""
        (function() {
            var links = document.querySelectorAll('a[href*="/article/"]');
            var result = [];
            links.forEach(function(a) {
                var match = a.href.match(/\\/article\\/([a-zA-Z0-9]+)/);
                if (match) {
                    result.push({id: match[1], title: a.innerText.trim().substring(0,80), url: a.href.split('?')[0]});
                }
            });
            return JSON.stringify(result);
        })()
        """)
        
        if val:
            try:
                for link in json.loads(val):
                    if link['id'] not in seen_ids:
                        seen_ids.add(link['id'])
                        all_links.append(link)
            except:
                pass
        
        # 滚动到底部
        cdp.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(2)
    
    return all_links
```

## 关键注意事项

1. **运行前必须unset代理**：`unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY all_proxy ALL_PROXY`
2. **防火墙双层放行**：iptables + nftables inet port_guard 都要加9222端口
3. **文章详情页不需要登录**：直接访问即可获取完整内容
4. **规则中心需按子分类遍历**：首页只显示部分文章，6个子分类各有独立文章列表
5. **CDP WS端点每次重启Chrome会变**：需要每次从 `/json` 重新获取
6. **websocket-client需要安装**：`pip3 install websocket-client --break-system-packages`

## CDP WebSocket稳定性（重要！）

**问题：CDP WebSocket连接在长时间连续使用（~30分钟）后会断开，导致爬虫批量失败。**

实测数据：
- v7爬虫（无重连）：运行30+分钟后，188/366篇失败（"socket is already closed"）
- 重试后再次断开：117/188篇失败
- 根因：Chrome内部WebSocket连接超时或内存泄漏，不是网络问题

**解决方案：**

1. **爬虫必须实现CDP自动重连** — 捕获WebSocket异常后重新获取WS端点并连接
2. **分批运行** — 每批100篇左右，不要一次跑600+篇。每批之间重启Chrome
3. **Chrome崩溃后需清理SingletonLock** — `rm -f /home/simon/douDianBrowsers/shop_main/SingletonLock` 再重启
4. **v8自动重连爬虫** — `/mnt/hdd/knowledge/scripts/crawl_v8_reconnect.py`，支持从链接type字段自动分类

**v8爬虫CDP重连代码片段：**
```python
class CDP:
    def _reconnect(self):
        try:
            if self.ws: self.ws.close()
        except: pass
        time.sleep(2)
        self._connect()  # 重新获取WS端点

    def call(self, method, params=None):
        try:
            self.ws.send(json.dumps(msg))
        except:
            self._reconnect()
            self.ws.send(json.dumps(msg))
        # ... recv with exception handling that triggers _reconnect()
```

**分批运行命令模板：**
```bash
# 每次只跑100篇，跑完重启Chrome再跑下一批
cd /mnt/hdd/knowledge/scripts && unset *_proxy
python3 -u crawl_v8_reconnect.py --links /mnt/hdd/knowledge/all_remaining_links.json --start 0 --limit 100
# 完成后重启Chrome，再跑下一批
python3 -u crawl_v8_reconnect.py --links /mnt/hdd/knowledge/all_remaining_links.json --start 100 --limit 100
```

**Chrome重启流程：**
```bash
pkill -9 -f "remote-debugging-port=9222"
rm -f /home/simon/douDianBrowsers/shop_main/SingletonLock
sleep 2
# 用terminal(background=true)启动
DISPLAY=:1 XAUTHORITY=/home/simon/.Xauthority google-chrome-stable --no-sandbox --disable-gpu \
  --remote-debugging-port=9222 --remote-debugging-address=0.0.0.0 \
  --user-data-dir=/home/simon/douDianBrowsers/shop_main \
  --no-first-run --no-default-browser-check --disable-dev-shm-usage \
  --disable-setuid-sandbox --proxy-pac-url=file:///tmp/direct.pac \
  --remote-allow-origins=* https://fxg.jinritemai.com/login/common
sleep 10  # 等Chrome完全启动
curl -s http://127.0.0.1:9222/json/version  # 验证
```
