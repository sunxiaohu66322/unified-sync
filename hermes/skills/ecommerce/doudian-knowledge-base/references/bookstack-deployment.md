# BookStack部署与导入参考

## Docker Compose配置

```yaml
version: "2"
services:
  bookstack:
    image: lscr.io/linuxserver/bookstack:latest
    container_name: bookstack
    environment:
      - PUID=1000
      - PGID=1000
      - TZ=Asia/Shanghai
      - APP_URL=http://192.168.0.194:8080
      - APP_KEY=base64:<generated_key>
    volumes:
      - /mnt/hdd/bookstack/config:/config
    ports:
      - 8080:80
    depends_on:
      - bookstack-db
    restart: unless-stopped

  bookstack-db:
    image: lscr.io/linuxserver/mariadb:latest
    container_name: bookstack-db
    environment:
      - PUID=1000
      - PGID=1000
      - TZ=Asia/Shanghai
      - MYSQL_ROOT_PASSWORD=root_pwd_2026
      - MYSQL_DATABASE=bookstackapp
      - MYSQL_USER=bookstack
      - MYSQL_PASSWORD=bookstack_pwd_2026
    volumes:
      - /mnt/hdd/bookstack/db:/config
    restart: unless-stopped
```

## 关键部署步骤

1. `mkdir -p /mnt/hdd/bookstack/{db,config}`
2. 创建docker-compose.yml
3. 配置Docker镜像源（国内必须）：编辑 `/etc/docker/daemon.json` 添加 `registry-mirrors`
4. `docker compose pull && docker compose up -d`
5. 等MariaDB完全启动（约30秒），再 `docker restart bookstack`
6. 修改 `/mnt/hdd/bookstack/config/www/.env` 中的DB连接参数和APP_KEY
7. `docker restart bookstack`
8. 验证：`curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8080` → 302

## API Token创建（数据库直插法）

```bash
# 1. 生成token ID和secret
TOKEN_ID=$(python3 -c "import secrets; print(secrets.token_hex(16))")
TOKEN_SECRET=$(python3 -c "import secrets; print(secrets.token_hex(32))")

# 2. 生成Bcrypt hash（必须！明文会报错）
BCRYPT_HASH=$(docker exec bookstack php -r "echo password_hash('${TOKEN_SECRET}', PASSWORD_BCRYPT);")

# 3. 插入数据库
docker exec bookstack-db mariadb -ubookstack -pbookstack_pwd_2026 bookstackapp -e "
INSERT INTO api_tokens (user_id, name, token_id, secret, expires_at, created_at, updated_at)
VALUES (1, 'import-bot', '${TOKEN_ID}', '${BCRYPT_HASH}', '2028-12-31', NOW(), NOW());
"
```

## 批量导入脚本核心逻辑

```python
import os, time, requests

BASE_URL = "http://127.0.0.1:8080/api"
TOKEN = "<token_id>:<token_secret>"
HEADERS = {"Authorization": f"Token {TOKEN}"}
SOURCE = "/mnt/hdd/knowledge/source_docs/doudian"

def api_call(method, endpoint, data=None, retry=3):
    url = f"{BASE_URL}/{endpoint}"
    for i in range(retry):
        r = getattr(requests, method)(url, headers=HEADERS, json=data, timeout=30)
        if r.status_code in (200, 201):
            return r.json()
        elif r.status_code == 429:
            time.sleep(5)
        else:
            return None
    return None

# 结构映射: Shelf > Book > Chapter > Page
# Shelf=抖店知识库, Book=rules/funcs/courses, Chapter=每50篇一组, Page=文档

def import_all():
    shelf = api_call("post", "shelves", {"name": "抖店知识库", "description": "抖音电商规则、功能、课程知识库"})
    shelf_id = shelf["id"]

    book_map = {
        "rules": ("规则中心", "抖店平台规则与规范"),
        "funcs": ("功能中心", "抖店平台功能与操作指南"),
        "courses": ("课程中心", "抖店运营课程与教程"),
    }

    for dirname, (book_name, book_desc) in book_map.items():
        book = api_call("post", "books", {"name": book_name, "description": book_desc, "shelves": [shelf_id]})
        book_id = book["id"]

        md_files = sorted([f for f in os.listdir(os.path.join(SOURCE, dirname)) if f.endswith('.md')])
        chapter_size = 50
        chapters = {}

        for i, md_file in enumerate(md_files):
            chap_idx = i // chapter_size
            if chap_idx not in chapters:
                chap = api_call("post", "chapters", {"name": f"{book_name} - 第{chap_idx+1}组", "book_id": book_id})
                chapters[chap_idx] = chap["id"]

            with open(os.path.join(SOURCE, dirname, md_file), 'r') as f:
                content = f.read()
            if len(content) > 50000:
                content = content[:50000] + "\n\n---\n*内容过长已截断*"

            api_call("post", "pages", {
                "name": md_file.replace('.md', ''),
                "book_id": book_id,
                "chapter_id": chapters[chap_idx],
                "markdown": content
            })
            time.sleep(0.35)  # 限速
```

## 增量更新脚本思路

```bash
# 1. 找出新增文件
find /mnt/hdd/knowledge/source_docs/doudian/ -name "*.md" -newer /mnt/hdd/bookstack/last_import_marker

# 2. 获取BookStack已有页面列表
curl -H "Authorization: Token ID:SECRET" "http://127.0.0.1:8080/api/pages?count=2000" | python3 -c "
import sys, json
data = json.loads(sys.stdin.read())
existing = {p['name'] for p in data['data']}
print(f'已有 {len(existing)} 页')
"

# 3. 对比去重后只导入新增文档
# 4. 更新marker
touch /mnt/hdd/bookstack/last_import_marker
```

## 修改管理员密码

```bash
# 生成Bcrypt hash
HASH=$(docker exec bookstack php -r "echo password_hash('NEW_PASSWORD', PASSWORD_BCRYPT);")
# 更新数据库
docker exec bookstack-db mariadb -ubookstack -pbookstack_pwd_2026 bookstackapp \
  -e "UPDATE users SET password='${HASH}' WHERE email='admin@admin.com';"
```

## 设置中文界面

修改 `/mnt/hdd/bookstack/config/www/.env`：
```
APP_LANGUAGE=zh_CN
```
然后 `docker restart bookstack`。

## 3号Windows桌面快捷方式

SSH编码问题导致中文.lnk创建失败，用 `.url` 格式替代：
```cmd
echo [InternetShortcut] > G:\Users\Administrator\Desktop\BookStack.url
echo URL=http://192.168.0.194:8080 >> G:\Users\Administrator\Desktop\BookStack.url
echo IconIndex=14 >> G:\Users\Administrator\Desktop\BookStack.url
echo IconFile=C:\Windows\System32\SHELL32.dll >> G:\Users\Administrator\Desktop\BookStack.url
```
