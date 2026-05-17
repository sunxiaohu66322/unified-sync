---
name: ecom-kb browser session
description: Playwright+Chrome profile 登录态保存方案实现记录
type: project
originSessionId: e9587ec4-9114-4150-a355-f31a1f4943f3
---
## Playwright + Chrome Profile 登录态保存

**实现文件**: `src/crawlers/browser_session.py`

**核心机制**:
- `launch_persistent_context(user_data_dir=...)` — Playwright 持久化 context，cookie/localStorage 自动保存在 profile 目录
- 首次运行 `ecom-kb browser-login douyin` 打开浏览器让用户手动登录
- 登录后 cookie 自动保存到 `data/browser_profiles/douyin/`
- 后续运行自动复用 profile，无需重新登录

**CLI 命令**:
- `ecom-kb browser-login <profile>` — 交互式登录（headed 模式）
- `ecom-kb browser-check <profile>` — 检查登录状态
- `ecom-kb browser-scrape <url>` — 用已登录浏览器抓取页面
- `ecom-kb crawl <crawler_name>` — 运行注册的爬虫

**预定义 profile**: douyin, doudian, doudian_school, 1688

**已注册爬虫**: douyin_video, platform_rules

**Why**: 抖店/抖音有价值的数据都需要登录才能访问，需要持久化登录态
**How to apply**: 新爬虫继承 BaseCrawler，使用 BrowserSession(profile_name) 获取已登录的浏览器实例
