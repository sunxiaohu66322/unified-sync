# BookStack API 写入参考

InfoRadar扫描结果自动写入BookStack知识库。此文件记录API调用模式。

## 连接信息
- URL: http://127.0.0.1:8080/api（内网）/ http://192.168.0.194:8080（外网）
- Auth: `Authorization: Token <id>:<secret>`
- Token ID: c35cdc1be6b68d11985995b11e4cc3ff
- Token Secret: 41d4c94457d870013d3441edc81762aa1a0b0328b4edb08e25ddc62a12e15a93

## AI技术雷达 Book
- Book ID: 1632
- Name: AI技术雷达
- Description: InfoRadar筛选的AI技术精华——Agent架构、MCP协议、Claude Code、电商自动化、写作工具等核心兴趣领域

## 写入流程（每次扫描）

### 1. 创建Chapter
```python
chapter_data = json.dumps({
    "book_id": 1632,
    "name": f"📡 雷达扫描 {date_str}",
    "description": f"InfoRadar自动扫描 - {date_str}",
    "priority": 0,
}).encode("utf-8")

req = urllib.request.Request(
    f"{BOOKSTACK_URL}/chapters",
    data=chapter_data,
    headers={"Authorization": BOOKSTACK_TOKEN, "Content-Type": "application/json"},
)
```

### 2. 创建核心兴趣Page
```python
page_data = json.dumps({
    "book_id": 1632,
    "chapter_id": chapter_id,
    "name": f"🔥 核心兴趣 {date_str}",
    "markdown": core_content,  # 完整markdown内容
    "tags": [{"name": "InfoRadar"}, {"name": date_str}],
}).encode("utf-8")

req = urllib.request.Request(
    f"{BOOKSTACK_URL}/pages",
    data=page_data,
    headers={"Authorization": BOOKSTACK_TOKEN, "Content-Type": "application/json"},
)
```

### 3. 创建探索发现Page（同上，换name和content）

## 陷阱
1. **必须用ProxyHandler({})绕过代理** — 1号Linux设了http_proxy，调本地BookStack会走代理导致连接失败
2. **API认证格式是 `Token id:secret`** — 不是Bearer也不是Basic
3. **Tags格式是数组** — `[{"name": "tag_name"}]`，不是字符串
4. **chapter_id必须传** — 否则page会创建到book根目录而非chapter下

## 搜索调取
```bash
# 搜索BookStack内容
cd /mnt/hdd/knowledge/scripts && python3 -u doudian_kb_tool.py "关键词" --mode bookstack --top 10

# 或直接API搜索
curl -s -H "Authorization: Token ID:SECRET" "http://127.0.0.1:8080/api/search?query=Agent架构&page=1&count=20"
```