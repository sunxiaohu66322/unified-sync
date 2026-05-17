---
name: hermes-asset-query
description: 从资产管理器查询资产数据，避免重复扫描。Hermes需要知道硬件信息、服务状态、知识存档时，直接查API而非重新检测。
trigger: 查资产, 硬件信息, 服务器配置, 知识存档, 资产管理器, asset query
---

# Hermes 资产查询技能

从资产管理器(http://192.168.0.194:8090)查询资产数据，避免重复扫描硬件/服务/知识。

## 核心原则

**不要重复扫描！** 主人问硬件信息、服务状态、有什么工具时，先查资产管理器API，只有数据过期（>7天）才重新扫描。

## API端点速查

### 1. 全局概况（最先查这个）
```bash
curl http://192.168.0.194:8090/api/hermes-context
```
返回：硬件列表、可控服务/工具、知识存档、扫描统计、Skills摘要

### 2. 硬件详情
```bash
# 查硬件列表
curl "http://192.168.0.194:8090/api/scan-result?category=%E7%A1%AC%E4%BB%B6"

# 查具体硬件详情（Markdown）
curl http://192.168.0.194:8090/api/knowledge-archive/A0291  # 1号Linux
curl http://192.168.0.194:8090/api/knowledge-archive/A0292  # 3号Windows
```

### 3. 按分类查询
```bash
# URL编码的中文分类名
curl "http://192.168.0.194:8090/api/scan-result?category=%E9%A1%B9%E7%9B%AE"    # 项目
curl "http://192.168.0.194:8090/api/scan-result?category=%E6%96%87%E6%A1%A3"    # 文档
curl "http://192.168.0.194:8090/api/scan-result?category=%E7%A8%8B%E5%BA%8F"    # 程序
curl "http://192.168.0.194:8090/api/scan-result?category=%E5%BC%80%E6%BA%90%E7%A8%8B%E5%BA%8F"  # 开源程序
curl "http://192.168.0.194:8090/api/scan-result?category=%E7%9F%A5%E8%AF%86%E5%AD%98%E6%A1%A3"  # 知识存档
curl "http://192.168.0.194:8090/api/scan-result?category=%E7%A1%AC%E4%BB%B6"    # 硬件
```

### 4. 搜索
```bash
curl "http://192.168.0.194:8090/api/assets?search=winrm"
```

### 5. 知识存档详情
```bash
curl http://192.168.0.194:8090/api/knowledge-archive/{ID}
```
返回完整Markdown内容，包含前因后果、源码、重建清单。

### 6. Skills列表
```bash
curl http://192.168.0.194:8090/api/skills
```

## 硬件资产ID对照

| 主机 | 资产ID | 摘要 |
|------|--------|------|
| 1号Linux (192.168.0.194) | A0291 | ASUS B85M-V5/i5-4590/16GB DDR3/4盘 |
| 3号Windows (192.168.0.107) | A0292 | Supermicro X10DAL-i/2xE5-2667v3/64GB/RTX2060/7盘 |

## 参考文件
- `references/port-guard-firewall.md` — 端口/防火墙排查
- `references/xunfei-proxy-18721-debug.md` — 讯飞代理调试
- `references/a0314-keyerror-500-fix.md` — API 500 KeyError排查与修复

## 使用场景

1. **主人问"1号机器什么配置"** → `curl /api/knowledge-archive/A0291` → 直接返回
2. **主人问"有什么服务在跑"** → `curl /api/hermes-context` → controllable字段
3. **主人问"winrm怎么配的"** → `curl /api/knowledge-archive/A0289` → 完整文档
4. **主人问"有什么项目"** → `curl /api/scan-result?category=项目` → 项目列表
5. **主人问"有什么技能"** → `curl /api/skills` → 87个Skills

## 常见故障与排查

### API返回500 Internal Server Error
**根因模式**：资产数据中某条记录缺少代码期望的字段（如`name`），排序/筛选时`a["name"]`直接取key崩溃。
**诊断**：`python3 -c "from app import load_assets; [print(i,a) for i,a in enumerate(load_assets().get('assets',[])) if 'name' not in a]"`
**修复**：1) 数据补字段 2) 代码改`.get("name", .get("cn_name", ""))`防崩
**重启**：`sudo systemctl restart asset-manager-web`

### /assets 返回404
这不是bug——应用没有`/assets`路由。正确URL：Web UI=`/`，API=`/api/assets`

## 数据更新

如果数据过期需要重新扫描：
```bash
# Linux硬件
python3 /tmp/hw_scan_linux.py > /tmp/hw_linux.json

# Windows硬件（通过SSH）
ssh Administrator@192.168.0.107 "powershell -ExecutionPolicy Bypass -File C:/temp/hw_scan.ps1"

# 项目/文档/程序扫描
python3 /home/simon/asset-manager/资产管理/scan_step1_projects.py  # Windows项目
python3 /home/simon/asset-manager/资产管理/scan_linux.py            # Linux全量
```
