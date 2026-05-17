# PORT_GUARD 防火墙 — 1号Linux节点关键设计

## 什么是 PORT_GUARD

1号Linux（`sun`, A0291, 192.168.0.194）的自定义iptables防火墙链，同时挂在INPUT和OUTPUT链上。

**设计原则**: 拒绝所有未明确放行的端口。只有在白名单中的端口才能被访问。

## 重要含义

**新增本地服务时必须同步添加PORT_GUARD规则**，否则服务会"看起来在监听"但连接被静默拒绝。

典型症状：
- `ss -tlnp` 显示服务在监听
- `Connection refused` 无论从本机还是远程连接
- 没有任何日志输出

## 已放行端口（截至2026-05-07）

完整列表见 `memory` 笔记，核心常用端口：
- 22 (SSH), 53, 80, 443, 445, 631
- 18721 ✅ 已添加（xunfei-proxy, 2026-05-07）
- 18792 ✅ 已添加（Phoenix MCP Server）
- 3000-3001, 3004, 3456, 5678
- 6333-6334, 6379, 7890
- 8000-8001, 8005, 8090-8091, 8384
- 8642-8643, 8765-8766, 8899, 9090
- 9119, 9120 ✅ 已添加（MCP Bridge）
- 11434, 18040, 18432, 18792, 18801
- 18998, 19011-19012, 19888, 22000
- 30000, 36597, 38080
- 49152-65535 (动态端口)

**未放行且经常需要排查的端口**:
- 18721 ❌ 曾经漏掉 → 2026-05-07 添加

## 排查 PORT_GUARD 问题的标准流程

当本地服务连接被拒绝时：

```bash
# 1. 确认服务确实在监听
ss -tlnp | grep <PORT>

# 2. 确认是从本机连接（排除网络问题）
python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:PORT/')"

# 3. 检查PORT_GUARD规则
sudo iptables -L PORT_GUARD -n | grep <PORT>

# 4. 如果未放行，添加规则
sudo iptables -I PORT_GUARD -p tcp --dport <PORT> -j ACCEPT -m comment --comment "<SERVICE>"

# 5. 持久化到 /etc/iptables/rules.v4
# 检查是否已有该端口，无则添加
grep -q "<PORT>" /etc/iptables/rules.v4 || \
  sudo sed -i '/--dport <PREV_PORT>/a -A PORT_GUARD -p tcp --dport <PORT> -j ACCEPT -m comment --comment "<SERVICE>"' \
  /etc/iptables/rules.v4
```

## PORT_GUARD vs DROP 默认策略

```
INPUT chain → PORT_GUARD chain → ACCEPT (if whitelisted) / REJECT (default DROP)
OUTPUT chain → PORT_GUARD chain → ACCEPT (if whitelisted) / REJECT (default DROP)
```

PORT_GUARD同时控制INPUT和OUTPUT，所以即使本机发起连接也会被拦截。

## 为什么 ss 显示监听但连接被拒绝

`ss -tlnp` 只检查端口是否被进程绑定到socket，不检查iptables规则。服务成功绑定后，如果PORT_GUARD DROP了该端口，包在到达应用层之前就被丢弃了。
