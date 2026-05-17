# AIHOT API 完整参考

来源：卡兹克伯乐Skill (khazix-skills/aihot/SKILL.md)，已适配Hermes环境。

## 先决条件：必须带User-Agent

`/api/public/*` 走 nginx UA 黑名单，默认 `curl/X.Y` 会被 403。**所有 curl 必须带浏览器 UA**：
```bash
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
```

**范围澄清**：UA要求只针对 `/api/public/*`。`/aihot-skill/` 安装入口nginx特意豁免UA黑名单。

## 路由优先级（第一原则）

**默认走精选** `items?mode=selected`——它是AI HOT每天精挑细选的"主菜单"。

- **仅当用户明确说"日报"** 二字才走 `daily`
- **仅当用户明确说"全部/完整/所有/全量"** 才走 `mode=all`
- "今天AI圈"、"过去24小时大新闻"、"最近AI圈有啥" = **默认精选 + since时间窗**

## 端点速览

| 端点 | 用途 | 主要参数 |
|---|---|---|
| `/api/public/daily` | 最新日报 | 无 |
| `/api/public/daily/{YYYY-MM-DD}` | 指定日期日报 | path: date |
| `/api/public/dailies` | 日报归档 | take (1-180, default 30) |
| `/api/public/items` | 全部AI动态 | mode/category/since/take/cursor/q |

约定：
- Base URL: `https://aihot.virxact.com`
- 鉴权：无（匿名）
- 限流：600 req/min/IP（串行调用，不要并发猛拉）
- items端点 `since` 限最近7天：不传等同 since=now-7d；早于7天自动截到7天前；未来时间→400
- `take` 上限100；想要更多走cursor翻页
- 完整OpenAPI 3.1规范：`https://aihot.virxact.com/openapi.yaml`

## 5个分类

| `items?category=` | `daily.sections[].label` |
|---|---|
| `ai-models` | 模型发布/更新 |
| `ai-products` | 产品发布/更新 |
| `industry` | 行业动态 |
| `paper` | 论文研究 |
| `tip` | 技巧与观点 |

## 常用查询模式

```bash
# 最近24小时精选（默认路径）
since=$(date -u -d '24 hours ago' +%Y-%m-%dT%H:%M:%SZ)
curl -sH "User-Agent: $UA" "https://aihot.virxact.com/api/public/items?mode=selected&since=$since&take=50"

# 关键词搜索（server-side，覆盖全池，不要客户端grep）
curl -sH "User-Agent: $UA" "https://aihot.virxact.com/api/public/items?q=OpenAI&take=30"

# 按分类+关键词
curl -sH "User-Agent: $UA" "https://aihot.virxact.com/api/public/items?category=paper&q=RAG&take=30"

# 指定日期日报
curl -sH "User-Agent: $UA" "https://aihot.virxact.com/api/public/daily/2026-05-07"

# 日报归档
curl -sH "User-Agent: $UA" "https://aihot.virxact.com/api/public/dailies?take=14"
```

## 翻页（cursor）

响应里有 `nextCursor`（opaque token），下次请求塞进 `cursor` 参数。`hasNext=false` 或 `nextCursor=null` 时停止。**cursor是不透明token，不要解析、递增、跨端点复用**。

## 关键词搜索 `q` 参数

- 至少2个字符（单字符GIN trigram退化为全表扫）
- 最长200字（超出自动截断）
- 跟其它参数(mode/category/since/take/cursor)正交叠加
- 在 title + 中文title + 中文summary 三列上 ILIKE 匹配

## 返回数据形态

### items 返回
```json
{
  "count": 50,
  "hasNext": true,
  "nextCursor": "eyJhIjoxNzE0OTk1MjAwMDAwLCJpIjoiY205eHl6MTIzIn0",
  "items": [
    {
      "id": "cm9abc456def789ghi012jkl3",
      "title": "中文标题（normalize过）",
      "title_en": "原英文标题（仅当与title不同时存在）",
      "url": "https://...",
      "source": "OpenAI Blog",
      "publishedAt": "2026-05-07T15:30:00.000Z",
      "summary": "中文摘要（LLM生成）",
      "category": "ai-models"
    }
  ]
}
```

字段不变量：
- 必有：id/url/source
- 可空：title_en/summary/publishedAt/category
- id是cuid字符串（25字符），**不要假设是数字**

### daily 返回
```json
{
  "date": "2026-05-07",
  "lead": { "title": "...", "leadParagraph": "..." },
  "sections": [{ "label": "模型发布/更新", "items": [...] }],
  "flashes": [...]
}
```

## 常见错误处理

- `{"error":"No daily report available yet."}` (404)：当天日报还没生成（北京时间08:00之前），建议拉昨天日报
- `{"error":"Invalid date format..."}` (400)：date必须是YYYY-MM-DD，UTC基准
- HTTP 429：单IP超600req/min，串行+翻页加200ms间隔

## 输出格式铁律

给用户看的内容**必须**是中文人话：
- ❌ 不要暴露：mode=selected、端点路径、限流、cursor、hasNext、nginx缓存
- ✅ 可以保留：时间窗、条数、"按发布时间倒序"等人话元信息
- 时间转北京时间+相对时间（"2小时前"而非ISO字符串）
- 默认输出title（中文），title_en只在用户要求英文时才用
- 数据源最多写一句"数据来自aihot.virxact.com"

## 不要做

- 不要把"今天AI圈"路由到daily——默认走selected+since
- 不要在用户没说"全部"时走mode=all
- 不要猜测/编造内容——永远以API返回为准
- 不要高频轮询——日报每天08:00才更新，items有5分钟缓存
- 不要并发猛拉翻页——串行+自然间隔
- 不要尝试解析/递增/跨端点复用cursor
- 公司维度/关键词查询用server-side `?q=`，不要客户端grep
- 不要在压缩/合并输出时丢掉每条的url
