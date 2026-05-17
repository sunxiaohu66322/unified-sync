---
name: ecom-kb project status
description: 电商知识库框架项目进度、位置和架构
type: project
originSessionId: e9587ec4-9114-4150-a355-f31a1f4943f3
---
## 项目：ecom-kb（电商知识库框架）

**位置**: `/g/Users/Administrator/.openclaw/workspace-kaifa-gongtou/projects/ecom-kb/`

**架构**: SQLite + FTS5全文搜索 + Obsidian Markdown导出 + 爬虫插件化 + Playwright持久化登录

**已完成**:
- Phase 1 核心框架：db.py（8张专业表+FTS5+触发器）、models.py、search.py、markdown.py、registry.py、CLI
- Phase 2 数据迁移：导入9个竞品Excel、67条抖音URL、65个Obsidian笔记
- 当前数据库共约145条记录
- Playwright + Chrome profile 登录态保存方案（browser_session.py）
- CLI命令：browser-login、browser-check、browser-scrape、crawl
- 爬虫注册：douyin_video、platform_rules

**进行中**:
- Lightpanda 安装（WSL网络慢，Zig已安装，Rust待安装）

**待完成**:
- Phase 3：爬虫实际运行测试（douyin_video、platform_rules）
- Phase 4：深度爬虫（doudian_product、doudian_school、1688、千川）
- Phase 5：优化（jieba分词、定时爬取、去重）

**Why**: 用户要把抖音商城内容全部扒取存本地做知识库，先搭框架再逐步填充
**How to apply**: 后续开发爬虫时，继承BaseCrawler实现crawl/parse，返回CrawlResult即可自动入库+导出Obsidian；需要登录的爬虫使用BrowserSession获取已登录浏览器