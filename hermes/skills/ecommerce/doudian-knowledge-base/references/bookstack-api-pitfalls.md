# BookStack API 踩坑记录

## 创建Chapter的正确endpoint

**错误**：`POST /api/books/{book_id}/chapters` → 返回 405 Method Not Allowed

**正确**：`POST /api/chapters`，body中传 `book_id` 字段

```bash
# 正确写法
curl -X POST "http://192.168.0.194:8080/api/chapters" \
  -H "Authorization: Token ID:SECRET" \
  -H "Content-Type: application/json" \
  -d '{"book_id":1640,"name":"章节名","description":"描述"}'

# 错误写法（405）
curl -X POST "http://192.168.0.194:8080/api/books/1640/chapters" ...
```

## localhost连接被拒绝

**现象**：`curl http://127.0.0.1:8080/api/books` 返回 `Connection refused`，但 `curl http://192.168.0.194:8080/api/books` 正常。

**原因**：Docker容器的端口映射绑定在 `0.0.0.0:8080`（`ss -tlnp` 可见），但iptables/Docker网络配置导致本机127.0.0.1访问不通。

**解决方案**：所有BookStack API调用统一使用LAN IP `192.168.0.194:8080`，不要用 `127.0.0.1:8080`。

## Book创建与书架关联

Book创建API不支持在body中直接传 `shelves` 关联书架。需要两步：

```bash
# Step 1: 创建book
curl -X POST "http://192.168.0.194:8080/api/books" \
  -d '{"name":"书名","description":"描述"}'
# 返回 {"id": 1640, ...}

# Step 2: 更新shelf，把新book加入
curl -X PUT "http://192.168.0.194:8080/api/shelves/1" \
  -d '{"name":"抖店知识库","books":[2,112,1074,1640]}'
# 注意：必须传完整的books数组（包含所有已有book的ID），否则会覆盖
```

## BookStack Docker启动顺序

1. `docker compose up -d` 后，容器立即显示 "Running"
2. 但MariaDB启动慢于BookStack，BookStack可能还在等待DB
3. 日志中出现 `Waiting for DB to be available` 后才会真正ready
4. 建议 `docker compose up -d` 后等 5-10秒再调API
5. 如果API返回空响应或500，`docker restart bookstack` 即可

## 批量创建Page的最佳实践

当需要创建20+页面时，用Python脚本 + requests库比逐个curl可靠：

```python
import requests, json

BASE = "http://192.168.0.194:8080/api"
HEADERS = {
    "Authorization": "Token ID:SECRET",
    "Content-Type": "application/json"
}

pages = [
    {"chapter_id": 1642, "name": "页面名", "markdown": "内容..."},
    # ...
]

for p in pages:
    resp = requests.post(f"{BASE}/pages", headers=HEADERS, json=p, timeout=15)
    if resp.status_code == 200:
        print(f"✅ {p['name']} → ID={resp.json().get('id')}")
    else:
        print(f"❌ {p['name']} → {resp.status_code}")
```

**注意**：content-length限制，单个page的markdown内容如果超过约50KB，考虑截断或拆分。
