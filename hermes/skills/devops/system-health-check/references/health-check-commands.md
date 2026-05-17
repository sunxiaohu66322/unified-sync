# 鸿蒙系统自检命令速查

可直接复制执行的完整命令集。

## 1号节点基础

```bash
# 系统信息（一次全出）
echo "=== 系统 ===" && uname -a && echo "=== 运行时间 ===" && uptime && echo "=== 内存 ===" && free -h && echo "=== 磁盘 ===" && df -h / /mnt/hdd && echo "=== CPU ===" && nproc

# Hermes版本
hermes version

# Hermes配置
cat ~/.hermes/config.yaml | head -80

# Gateway进程
ps aux | grep -i hermes | grep -v grep | head -10
```

## MCP工具链

```bash
# MCP配置
grep -A 5 'mcp_servers' ~/.hermes/config.yaml | head -60

# MCP进程
ps aux | grep mcp | grep -v grep
```

## 抖店知识库

```bash
python3 -c "
import chromadb
client = chromadb.PersistentClient(path='/mnt/hdd/knowledge/chromadb')
collections = client.list_collections()
for c in collections:
    count = c.count()
    print(f'  {c.name}: {count} 条记录')
print(f'总集合数: {len(collections)}')
"
```

## Phoenix凤凰系统

```bash
# 1号数据
cat ~/.hermes/phoenix/data/evolution.json | python3 -m json.tool

# 1号代码（通常不存在）
ls ~/.hermes/phoenix/*.py

# 1号配置
grep -A 20 'smart_model_routing\|phoenix' ~/.hermes/config.yaml

# 3号Phoenix
ssh -o ConnectTimeout=5 -i ~/.ssh/id_ed25519_simon Administrator@192.168.0.107 \
  "dir C:\Users\Administrator\.hermes\phoenix\ && type C:\Users\Administrator\.hermes\phoenix\config.json | findstr version"
```

## 3号Windows节点

```bash
# SSH连通
ssh -o ConnectTimeout=5 -i ~/.ssh/id_ed25519_simon Administrator@192.168.0.107 "echo OK"

# 系统信息
ssh -i ~/.ssh/id_ed25519_simon Administrator@192.168.0.107 \
  "systeminfo | findstr /c:\"OS\" /c:\"Total Physical\""

# Hermes进程
ssh -i ~/.ssh/id_ed25519_simon Administrator@192.168.0.107 \
  "wmic process where \"name like '%%python%%'\" get processid,commandline 2>nul | findstr /i hermes"

# Bridge健康
ssh -i ~/.ssh/id_ed25519_simon Administrator@192.168.0.107 \
  "curl -s http://127.0.0.1:9120/health"

# Bridge端口
ssh -i ~/.ssh/id_ed25519_simon Administrator@192.168.0.107 \
  "netstat -an | findstr 9120"
```

## 附加服务

```bash
# WebUI (8768)
curl -s http://127.0.0.1:8768/health

# Qdrant (6333)
curl -s http://127.0.0.1:6333/collections | head -5

# 资产管理器 (8090) — 注意/health未实现，用首页检查
curl -s http://127.0.0.1:8090/ | head -5

# Docker容器
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

# 监听端口
ss -tlnp | grep -E '18040|8768|6333|8090|9120'
```
