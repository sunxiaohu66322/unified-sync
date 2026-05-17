# PAC规则代理文件

路径：`/home/simon/.doudian_browsers/proxy.pac`

## 内容

```javascript
function FindProxyForURL(url, host) {
    // 直连名单：国内网站
    var direct_domains = [
        "jinritemai.com", "toutiao.com", "bytedance.com", "feishu.cn",
        "baidu.com", "taobao.com", "jd.com", "alipay.com", "qq.com",
        "weixin.qq.com", "weibo.com", "douyin.com", "tiktok.com",
        "cn", "com.cn", "gov.cn", "edu.cn"
    ];
    for (var i = 0; i < direct_domains.length; i++) {
        if (dnsDomainIs(host, direct_domains[i]) || host.indexOf(direct_domains[i]) !== -1) {
            return "DIRECT";
        }
    }
    // 其他全部走代理（GitHub等被墙网站）
    return "SOCKS5 127.0.0.1:7890; SOCKS 127.0.0.1:7890; DIRECT";
}
```

## 用途

Chrome启动时通过 `--proxy-server="pac+file:///home/simon/.doudian_browsers/proxy.pac"` 加载。

国内网站(jinritemai.com等)直连，海外被墙网站(GitHub等)走代理。
