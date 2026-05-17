# 调试记录：xunfei-proxy 18721端口Connection Refused

## 根因

PORT_GUARD拦截了18721端口（INPUT chain policy=DROP，未放行端口全部丢弃）

## 关键发现

`ss -tlnp`显示进程在监听，但iptables DROP了数据包。socket绑定状态和防火墙规则是两个独立层面。

## 解决方案

```bash
# 临时
sudo iptables -I PORT_GUARD -p tcp --dport 18721 -j ACCEPT

# 持久化到 /etc/iptables/rules.v4
```

## 教训

新增本地服务必须同步添加PORT_GUARD规则。详见 `references/port-guard-firewall.md`
