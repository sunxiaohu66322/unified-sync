# Chrome Linux 启动参考 (2026-05-07 实测)

## 环境
- 主机: 1号Linux (192.168.0.194)
- VNC: TigerVNC :1 (1280x800)
- Chrome: `/usr/bin/google-chrome-stable`
- BrowserClaw npm: `/home/simon/.npm-global/lib/node_modules`
- mihomo端口: 7890 (SOCKS5)

## Chrome启动脚本 /tmp/start_chrome_cdp.sh

```bash
#!/bin/bash
export DISPLAY=:1
export XAUTHORITY=/home/simon/.Xauthority
unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY all_proxy ALL_PROXY no_proxy NO_PROXY
google-chrome-stable --no-sandbox --disable-gpu \
  --remote-debugging-port=9222 \
  --remote-debugging-address=0.0.0.0 \
  --user-data-dir=/home/simon/douDianBrowsers/shop_main \
  --no-first-run --no-default-browser-check \
  --disable-dev-shm-usage --disable-setuid-sandbox \
  --proxy-pac-url=file:///tmp/direct.pac \
  --remote-allow-origins=* \
  https://fxg.jinritemai.com/login/common
```

## PAC文件 /tmp/direct.pac

```javascript
function FindProxyForURL(url, host) {
    var direct_domains = [
        "jinritemai.com", "toutiao.com", "bytedance.com", "feishu.cn",
        "baidu.com", "taobao.com", "jd.com", "alipay.com", "qq.com",
        "weixin.qq.com", "weibo.com", "douyin.com", "tiktok.com"
    ];
    for (var i = 0; i < direct_domains.length; i++) {
        if (dnsDomainIs(host, direct_domains[i]) || host.indexOf(direct_domains[i]) !== -1) {
            return "DIRECT";
        }
    }
    return "SOCKS5 127.0.0.1:7890; SOCKS 127.0.0.1:7890; DIRECT";
}
```

## 关键参数说明

| 参数 | 作用 | 备注 |
|------|------|------|
| `--no-sandbox` | 绕过Linux沙箱 | 必须，Chrome在容器中运行需要 |
| `--disable-gpu` | 禁用GPU加速 | 避免GPU崩溃 |
| `--remote-debugging-port=9222` | CDP调试端口 | BrowserClaw连接此端口 |
| `--remote-allow-origins=*` | 允许WebSocket连接 | 防止403 Forbidden |
| `--proxy-pac-url=file:///tmp/direct.pac` | 代理自动配置 | 国内直连，海外走mihomo |
| `--remote-debugging-address=0.0.0.0` | 监听所有网卡 | SSH隧道可访问 |
| `--user-data-dir=...` | 浏览器配置目录 | 登录态/Cookie保存在此 |

## 启动流程

```bash
# 1. 杀掉旧Chrome和守护脚本
pkill -9 -f chrome; pkill -9 -f start_chrome; sleep 2

# 2. 启动
/tmp/start_chrome_cdp.sh &
sleep 8

# 3. 验证CDP可用
curl -s http://127.0.0.1:9222/json/version
# → {"Browser":"Chrome/146.0.7680.164","Protocol-Version":"1.3",...}

# 4. BrowserClaw连接
http_proxy= https_proxy= all_proxy= python3 << 'EOF'
import sys, os
for k in ['http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY', 'all_proxy', 'ALL_PROXY']:
    os.environ.pop(k, None)
sys.path.insert(0, '/home/simon/.hermes/skills/ecommerce/browserclaw-bridge/scripts')
from browserclaw_bridge import BrowserClawBridge
bc = BrowserClawBridge()
bc.connect(cdp_url='http://127.0.0.1:9222')
snap = bc.snapshot()
print(snap.get('snapshot', '')[:500])
EOF
```

## BrowserClaw连接后验证

```python
# 检查页面标题
curl -s http://127.0.0.1:9222/json | python3 -c "
import sys, json
tabs = json.load(sys.stdin)
for t in tabs[:1]:
    print(f\"Title: {t.get('title','')}\")
    print(f\"URL: {t.get('url','')}\")
"
# 正常: Title: 抖店登录-抖店后台-抖音电商后台
```

## 常见问题

| 问题 | 原因 | 解决 |
|------|------|------|
| Connection refused | Chrome未启动或端口错 | 检查ps aux \| grep chrome |
| 403 Forbidden on WS | 缺--remote-allow-origins=* | 加参数重启Chrome |
| ERR_PROXY_CONNECTION_FAILED | all_proxy环境变量指向不存在端口 | unset all_proxy + PAC文件 |
| 页面显示"No internet" | Chrome用了代理访问国内网站 | 用PAC文件，国内DIRECT |
| CDP连上但页面空白 | PAC文件域名列表不全 | 补充域名到direct_domains |
