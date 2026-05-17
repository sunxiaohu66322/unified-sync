# A0314 KeyError 500 Bug — 2026-05-09

## 症状
`curl http://192.168.0.194:8090/api/assets` 返回 500 Internal Server Error

## 根因
资产 A0314（RTK Token压缩器）只有 `cn_name` 字段，没有 `name` 字段。
`app.py` 第365行排序逻辑 `filtered.sort(key=lambda a: a["name"].lower())` 直接取key → KeyError

## 修复
1. **数据修复**：给A0314补 `name` 字段（值=cn_name）
2. **代码防御**：`a["name"]` → `a.get("name", a.get("cn_name", ""))`
3. **重启服务**：`sudo systemctl restart asset-manager-web`

## 诊断命令
```bash
# 快速定位缺失name的资产
cd /home/simon/asset-manager/资产管理/web
python3 -c "
from app import load_assets
for i, a in enumerate(load_assets().get('assets', [])):
    if 'name' not in a:
        print(f'Asset #{i} missing name: {a.get(\"asset_id\",\"?\")} cn_name={a.get(\"cn_name\",\"?\")}')
"
```

## 教训
- 资产数据schema不强制，手动添加的资产可能缺字段
- 排序/筛选代码必须用 `.get()` 防御，不能假设字段存在
- 500错误时用 `python3 -c "from app import app; ..."` 本地复现比看日志更快
