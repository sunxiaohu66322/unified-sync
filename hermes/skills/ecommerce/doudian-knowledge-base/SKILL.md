---
name: doudian-knowledge-base
description: 抖店知识库统一管理——爬取、维护、查询（三合一搜索：ChromaDB向量+BookStack全文+关键词grep）、变动审计。遇到抖店规则/功能/运营问题必须先查本地知识库再搜网。
version: 1.1
---

# 抖店知识库管理

## 概述

主人的抖店知识库存储在 `/mnt/hdd/knowledge/`，包含从 school.jinritemai.com 爬取的官方文档。知识库是回答主人抖店规则/运营问题的唯一权威来源——绝不能凭记忆回答，必须先查库。

**重要：抓取必须写脚本，不能靠AI来抓。** 主人明确要求用Python脚本批量爬取，不要用AI工具逐页采集。

## 目录结构

```
/mnt/hdd/knowledge/
├── source_docs/doudian/
│   ├── rules/          # 规则中心（106篇）
│   ├── funcs/          # 功能中心（942篇）
│   ├── courses/        # 课程中心（544篇，38篇为图片格式无法文本化）
│   └── shop_info/      # 店铺概览
├── scripts/
│   ├── doudian_crawler_v3.py  # 规则中心专用爬虫（稳定）
│   ├── doudian_crawler_v4.py  # 全站爬虫（有菜单API时序bug，不可用）
│   ├── doudian_crawler_v5.py  # 全站爬虫（预获取菜单ID，可用）
│   ├── doudian_crawler_v5.1.py # markitdown增强版（更干净的MD输出）
│   ├── doudian_courses_crawler.py # 课程中心专用爬虫（v5.2，JS fetch分页）
│   ├── doudian_crawler_v7_scrapling.py # CDP+Scrapling Selector全站爬虫（1号Linux）
│   ├── crawl_collect_links.py  # 链接收集脚本（CDP滚动收集文章链接）
│   ├── crawl_v7_paginated.py   # CDP分页版爬虫（功能中心109页分页）
│   ├── crawl_funcs_paginated.py # 功能中心分页爬虫（CDP点击翻页）
│   ├── crawl_articles_content.py # CDP文章内容抓取（逐篇导航+提取）
│   ├── crawl_v8_reconnect.py     # v8 CDP文章抓取（自动重连+多分类支持）
│   ├── crawl_v9_batch.py         # v9 CDP文章抓取（分批刷新+自动重启Chrome+3次重试，推荐）
│   ├── crawl_articles_api.py   # API文章内容抓取（API方式，有404问题）
│   ├── doudian_import_all.py       # ChromaDB全量入库（rules+funcs+courses+tips，MiniLM）
│   ├── doudian_import_incremental.py # ChromaDB增量入库（courses+tips）
│   ├── doudian_import_db.py        # 旧入库脚本（仅rules，已废弃）
│   ├── doudian_fix_tips.py         # 修复tips：按章节拆分重新入库
│   ├── doudian_rebuild_v3.py       # v3全量重建（text2vec-base-chinese，推荐）
│   ├── rule_search.py             # 规则关键词查询工具（AND逻辑+摘要+分类过滤）— 旧版，已被v2替代
│   ├── rule_search_v2.py          # 规则关键词查询工具v2（交互式搜索+多关键词高亮+HTML保存+拼音模糊匹配）
├── chromadb/                    # ChromaDB向量库数据（156MB+）
├── doudian_cookies.json       # 登录Cookies
├── doudian_crawl_state.json   # v3状态
├── doudian_crawl_v5_state.json # v5/v5.1共用状态
└── venv/                      # Python venv（markitdown等依赖）
```

## 爬虫版本说明

| 版本 | 覆盖范围 | 状态 | 问题 |
|------|----------|------|------|
| v3 | 规则中心7大类 | 稳定可用 | 只爬规则中心 |
| v4 | 规则+功能+课程 | 不可用 | 菜单API捕获时序问题导致崩溃 |
| v5 | 功能+课程中心 | 可用 | 用预获取的菜单ID绕过v4的bug |
| v5.1 | 功能+课程中心(markitdown增强) | 可用 | Playwright渲染+markitdown转MD，内容更干净；课程中心菜单未捕获 |
| v5.2 | 课程中心专用 | 可用 | JS fetch直接调API分页，只采图文课(obj_type=1)，跳过视频/学习计划 |
| v7 | 全站（CDP+Scrapling） | 可用 | 1号Linux CDP+Scrapling Selector，无需3号Windows，文章详情页无需登录 |
| v7-paginated | 功能中心（CDP分页） | 可用 | CDP点击`<li>`页码翻页，109页1040篇，4秒/篇偏慢 |
| v7-api | 全站（API链接+CDP内容） | 部分可用 | API收集链接快（课程500篇、功能901篇），但文章详情API返回404需msToken |
| v8 | 全站（CDP自动重连） | 可用 | v7基础上加CDP WebSocket自动重连+多分类支持（从link.type字段），但Chrome崩溃后无法恢复 |
| v9 | 全站（分批+重连+自动重启Chrome） | **推荐** | v8基础上加：每40篇主动刷新CDP连接、Chrome崩溃自动pkill+重启、3次重试、从link.type自动分类。**实测稳定运行500+篇**。脚本：`crawl_v9_batch.py`，state文件：`doudian_crawl_v9_state.json` |

## 学习中心URL结构（2026-05更新）

**重要：学习中心URL已变更！** 旧路径 `/lei/index` 已废弃，新路径如下：

| 板块 | URL | 说明 |
|------|-----|------|
| 首页 | `https://school.jinritemai.com/doudian/web/home` | 学习中心首页 |
| 规则中心 | `https://school.jinritemai.com/doudian/web/rules` | 规则中心入口 |
| 规则子分类 | `https://school.jinritemai.com/doudian/web/rules/{cat_id}?tabKey=rules` | 按分类浏览 |
| 功能中心 | `https://school.jinritemai.com/doudian/web/funcs` | 功能中心入口 |
| 课程中心 | `https://school.jinritemai.com/doudian/web/subject` | 课程中心入口 |
| 案例中心 | `https://school.jinritemai.com/doudian/web/ecomcase` | 案例中心入口（332篇已收集链接，待下载正文） |
| 文章详情 | `https://school.jinritemai.com/doudian/web/article/{article_id}` | 文章详情页 |

**规则中心子分类ID（2026-05）：**
| 分类名 | cat_id |
|--------|--------|
| 规则总则 | nHetitZRPKQS |
| 资金结算 | nHc6aiutt3LB |
| 经营成长 | 11677 |
| 实施细则 | 11685 |
| 规则解读 | nHUSTS29WydQ |
| 协议专区 | 11694 |
| 规则议事厅 | ruleHouse |

**关键发现：文章详情页不需要登录！** 即使学习中心首页显示"立即登录"，直接访问文章URL也能看到完整内容。

## 爬取流程

### 核心原则（主人明确要求）
**不要后台跑！遇到登录/滑块验证码时：浏览器置顶 + 蜂鸣提示，等主人手动处理。**

主人原话："你别后台跑，出现了登录状态，这种滑块你控制不了，你就直接控制浏览器，把页面放到最前面，由我来登录，记得放提示音。"

### 架构选择

| 方案 | 优点 | 缺点 |
|------|------|------|
| **1号Linux + CDP + Scrapling Selector** | 本地操作、无需SSH | 需要Chrome CDP运行 |
| 1号Linux + 本地Playwright | 无 | 没有浏览器环境 |
| 1号Linux + CDP连接3号Edge | 复用已有登录态 | 3号Edge在Session 0，窗口不可见 |
| **3号本地Python + CDP连本地Edge** | 浏览器可见（需RDP） | 需要上传脚本 |
| 3号本地Python + pythonw（无窗口） | 后台可跑 | 无法人工处理验证码 |

**推荐方案1（1号Linux）：CDP + Scrapling Selector** — 在1号Linux本地Chrome CDP上操作，用websocket-client连接CDP获取HTML，用Scrapling Selector解析正文。无需SSH到3号。

**推荐方案2（3号Windows）：3号本地Python + CDP连本地Edge** — 主人RDP进去能看到浏览器自动爬，遇到验证码自动置顶+蜂鸣，主人手动过一下继续。

### 1号Linux CDP + Scrapling Selector模式（推荐）

1号Linux有Chrome CDP 9222端口，可以直接用Python websocket-client连接CDP操控浏览器，用Scrapling Selector解析HTML。

**启动Chrome CDP：**
```bash
# 确保防火墙放行9222（双层防火墙都要加）
sudo iptables -A INPUT -p tcp --dport 9222 -j ACCEPT
# nftables也要加（如果用了port_guard）

# 启动Chrome（PAC代理+CDP）
DISPLAY=:1 bash /tmp/start_chrome_cdp.sh
```

**CDP连接模板：**
```python
import json, websocket, time
from urllib.request import urlopen

# 获取WS端点
resp = urlopen('http://127.0.0.1:9222/json')
pages = json.loads(resp.read())
ws_url = [p for p in pages if p['type']=='page'][0]['webSocketDebuggerUrl']
ws = websocket.create_connection(ws_url)

def cdp_call(ws, method, params=None, msg_id=[1]):
    msg = {"id": msg_id[0], "method": method}
    if params: msg["params"] = params
    ws.send(json.dumps(msg))
    cid = msg_id[0]; msg_id[0] += 1
    while True:
        r = json.loads(ws.recv())
        if r.get('id') == cid: return r

# 导航
cdp_call(ws, "Page.navigate", {"url": "https://school.jinritemai.com/doudian/web/rules"})
time.sleep(6)

# 获取HTML
r = cdp_call(ws, "Runtime.evaluate", {"expression": "document.documentElement.outerHTML", "returnByValue": True})
html = r.get('result',{}).get('result',{}).get('value','')

# 用Scrapling Selector解析
from scrapling import Selector
doc = Selector(html)
title = doc.css_first('h1').text(strip=True)
content = doc.css_first('[class*="article-content"]').text(separator='\n')
```

**Scrapling使用陷阱：**
1. **DynamicFetcher的cdp_url不能连接已有浏览器** — 会报"Cannot create context with connected browser"，必须用独立Chrome实例或websocket-client直连
2. **StealthyFetcher对SPA页面效果差** — 抖店学习中心是SPA，StealthyFetcher.fetch()返回空内容或重定向到首页
3. **环境变量http_proxy会破坏国内站访问** — 必须unset所有proxy环境变量再运行Scrapling/Playwright，否则国内站走代理导致连接失败
4. **Scrapling Selector是纯解析器，不渲染JS** — 必须先通过CDP/Playwright获取渲染后的HTML，再传给Selector解析

### 3号Windows CDP模式（备选）

### 1. 检查3号Edge的CDP是否可用
```bash
ssh 3号 'curl -s http://127.0.0.1:9224/json'
```
如果返回webSocketDebuggerUrl列表，说明CDP可用。

### 2. 上传脚本到3号
```bash
scp crawler_v6.py Administrator@3号IP:C:/tmp/
scp doudian_cookies.json Administrator@3号IP:C:/tmp/doudian_knowledge/
ssh 3号 'mkdir C:\tmp\doudian_knowledge\source_docs\funcs C:\tmp\doudian_knowledge\source_docs\courses C:\tmp\doudian_knowledge\source_docs\rules'
```

### 3. 启动爬虫

**⚠️ 关键：不要用`start /b`或`Start-Process -WindowStyle Hidden`启动Python爬虫！** 这些方式会导致Python的`open()`写日志文件静默失败（进程在跑但日志不写入）。

```bash
# 唯一可靠方式：SSH前台执行（用terminal background=true后台化）
ssh 3号 'cd /d C:\tmp && C:\Python311\python.exe -u cdp_crawler_v6.py'
# 在Hermes中用 terminal(background=true) 运行此命令

# 错误方式（日志文件不会写入！）：
# ssh 3号 'cd /d C:\tmp && start /b pythonw.exe -u cdp_crawler_v6.py'
# ssh 3号 'powershell Start-Process -WindowStyle Hidden python.exe ...'
```

### 4. 查看爬取状态
```powershell
# 在3号上运行 check_progress.ps1
Get-ChildItem C:\tmp\doudian_knowledge\source_docs\funcs -File | Measure | Select -Expand Count
Get-Content C:\tmp\doudian_knowledge\crawl_v6.log -Tail 20
```

### 5. 重建ChromaDB向量库
爬取新内容后需要重建向量库才能被RAG查询到。

**重要：chromadb和sentence-transformers都装在系统Python，不在venv里！** 用 `python3`（系统），不要用 `/mnt/hdd/knowledge/venv/bin/python`。

```bash
# 全量入库（所有目录：rules/funcs/courses/tips）
cd /mnt/hdd/knowledge/scripts && python3 -u doudian_import_all.py

# 增量入库（只处理courses和tips，跳过已有ID）
cd /mnt/hdd/knowledge/scripts && python3 -u doudian_import_incremental.py
```

**当前生产集合：doudian_v3** — 13400条切片，text2vec-base-chinese模型，中文检索质量已验证（2026-05-08重建，子目录旧数据已清理，标题乱码已修复）。
旧集合 doudian_knowledge（MiniLM）和 doudian_rules_zh 已删除（2026-05-05）。

**资产ID：A0313**（旧A0293已废弃）

**集合结构：**
- `doudian_v3` — 生产集合（推荐），text2vec-base-chinese，22099条
  - rules / funcs / courses / tips（按source字段区分）

**入库参数：** chunk_size=800, overlap=200, batch_size=30, cosine距离

**检索质量差时** — 如果测试查询返回不相关结果，大概率是embedding模型不适合中文。DefaultEmbeddingFunction（all-MiniLM-L6-v2）对中文检索质量极差，必须用中文专用模型。

**推荐方案：text2vec-base-chinese（sentence-transformers）**
```bash
# v3全量重建脚本（推荐）— 必须设离线模式避免HuggingFace网络错误
cd /mnt/hdd/knowledge/scripts && unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY all_proxy ALL_PROXY && export HF_HUB_OFFLINE=1 && export TRANSFORMERS_OFFLINE=1 && python3 -u doudian_rebuild_v3.py
```
- 集合名：`doudian_v3`（与旧 `doudian_knowledge` 并存，确认质量后可删旧）
- 模型：shibing624/text2vec-base-chinese（768维，中文专用）
- tips按章节拆分（8个独立章节，不再碎片化）
- sentence-transformers 5.4.1 已装在系统Python

**如果需要手动删除旧集合：**
```bash
python3 -c "
import chromadb
client = chromadb.PersistentClient(path='/mnt/hdd/knowledge/chromadb')
client.delete_collection('doudian_knowledge')
print('已删除')
"
```

## 变动审计（定期检查知识库更新）

主人会定期要求查看知识库最近变动。标准流程：

1. 扫描源文档变动：`find /mnt/hdd/knowledge/source_docs/doudian/ -type f -mtime -7 -printf '%T+ %p\n' | sort -r`
2. 按日期+目录分组统计（rules/funcs/courses/tips/external）
3. 检查ChromaDB、脚本、状态文件的变动
4. 生成摘要报告，重点标注：新规/修订通知、高频违规细则、经营管理类变更
5. 保存到 `/mnt/hdd/knowledge/变动摘要报告_YYYY-MM-DD.md`

**报告格式要点：** 按严重程度分级（🔴新规/🟡违规/🟢经营/🔵其他），附注意事项（Cookies过期、未入库内容等）。

详细脚本见 `scripts/kb-change-audit.sh`。

## 统一查询工具（doudian_kb_tool.py）

**2026-05-12 合并更新**：三个旧搜索脚本（rule_search.py / rule_search_v2.py / kb_query.py）已合并为统一的 `doudian_kb_tool.py`（730行），旧脚本已标记 DEPRECATED。

### 查询铁律

**遇到抖店问题时，必须先查本地知识库，再搜网！**

判断信号：用户提到"抖店"、"规则"、"违规"、"处罚"、"体验分"等关键词，或问"怎么操作"、"什么规则"、"会不会被罚"。

### CLI用法

```bash
# 基本搜索（默认三合一：grep+chroma+bookstack）
cd /mnt/hdd/knowledge/scripts && unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY all_proxy ALL_PROXY && export HF_HUB_OFFLINE=1 && export TRANSFORMERS_OFFLINE=1 && python3 -u doudian_kb_tool.py "关键词" --top 10

# 只用grep搜索
python3 -u doudian_kb_tool.py 虚假交易 --mode grep --top 5

# 只用向量语义搜索
python3 -u doudian_kb_tool.py 违规 处罚 --mode chroma --top 5

# 只用BookStack全文搜索
python3 -u doudian_kb_tool.py 体验分 --mode bookstack --top 5

# 变动审计（最近7天新增/修改的文件）
python3 -u doudian_kb_tool.py --audit 7

# 保存HTML高亮报告
python3 -u doudian_kb_tool.py 低价引流 --save

# 拼音模糊搜索
python3 -u doudian_kb_tool.py tyf  # → 匹配"体验分"

# JSON格式输出
python3 -u doudian_kb_tool.py 违规 --json
```

### Python import调用

```python
import sys; sys.path.insert(0, '/mnt/hdd/knowledge/scripts')
from doudian_kb_tool import search, audit_changes

# 统一搜索入口，mode可选 grep/chroma/bookstack/all
r = search(['低价引流'], mode='grep', top=5)
# 返回: {'grep': [...], 'chroma': [...], 'bookstack': [...], 'merged': [...]}

# grep结果结构
for item in r['grep']:
    print(f"[{item['label']}] {item['title']} ({item['count']}处匹配)")
    # 字段: source, category, label, filename, title, count, matched_lines, summaries, content

# chroma结果结构
for item in r['chroma']:
    print(f"[向量] {item['title']} (距离={item['distance']:.3f})")

# 变动审计
changes = audit_changes(days=7)
for c in changes:
    print(f"[{c['category']}] {c['filename']} ({c['size_kb']}KB, {c['mtime']})")
```

### 搜索结果自动保存

每次搜索结果自动追加到 `/mnt/hdd/knowledge/recent_matches.md`（保留最近50次搜索）。

### 三路搜索说明

| 搜索方式 | 特点 | 适用场景 |
|----------|------|----------|
| grep关键词 | 逐字精确匹配，AND逻辑 | 确切关键词搜索 |
| ChromaDB向量 | 语义理解，搜"违规"能找到"处罚" | 概念性查询 |
| BookStack全文 | 覆盖所有1594篇文档 | 全面搜索 |

结果自动合并去重，ChromaDB结果优先（语义最智能）。

### 拼音映射表

| 拼音 | 关键词 | 拼音 | 关键词 |
|------|--------|------|--------|
| wg | 违规 | xj | 虚假 |
| cf | 处罚 | fk | 罚款 |
| jy | 交易 | dd | 订单 |
| sh | 售后 | tk | 退款 |
| sp | 商品 | jg | 价格 |
| dj | 低价 | yl | 引流 |
| dp | 店铺 | tyf | 体验分 |
| wl | 物流 | fh | 发货 |
| zb | 直播 | gz | 规则 |
| gn | 功能 | kc | 课程 |

### 查询流程

1. **查本地知识库**（必须先做）→ 用 `doudian_kb_tool.py` 搜索
2. **找到相关结果** → 直接基于知识库内容回答，标注来源
3. **没找到或不够** → 再用web_search搜网补充，标注"此信息来自网络，可能不是最新版"

### 陷阱

1. **绝不能凭记忆回答规则问题** — 知识库是唯一权威来源，说错比不说更严重
2. **必须unset代理环境变量** — 否则ChromaDB和BookStack连接会失败
3. **必须设HF_HUB_OFFLINE=1** — 否则sentence-transformers会尝试联网下载模型
4. **ChromaDB搜索约需10秒** — 模型加载+向量计算，不要误判为卡死
5. **BookStack搜索可能返回空content** — preview_content字段有时为空，但title和url仍有价值

## 抖店学习中心API端点（2026-05发现）

学习中心是SPA应用，但后端有完整的REST API。部分API需要msToken认证（从cookies获取）。

### 已验证可用的API

| API | 用途 | 认证 | 示例 |
|-----|------|------|------|
| `/api/eschool/v2/library/menu/list?node_id=7237&graphId=312` | 功能中心菜单树 | Cookie | 返回4个顶层分类+子分类 |
| `/api/eschool/v2/library/menu/list?node_id=11712&graphId=312` | 商家子分类菜单 | Cookie | 返回19个子分类 |
| `/api/eschool/v2/library/article/list?node_id=xxx&page=N&page_size=20&desc=published_at` | 文章列表（分页） | Cookie | 返回文章ID+标题+total |
| `/api/eschool/v2/library/lesson/list?page=N&page_size=20&complex_order=1` | 课程列表（分页） | Cookie | 返回课程ID+标题，total=500 |
| `/api/eschool/v1/library/article/detail?id=xxx&graphId=312` | 文章详情 | Cookie+msToken | **返回404！需msToken** |

### 功能中心菜单树（2026-05）

**顶层4分类：**
| 分类 | node_id | 文章数 |
|------|---------|--------|
| 商家 | 11712 | 1090 |
| 达人 | 11713 | 201 |
| MCN机构/团长/抖客 | 11714 | 39 |
| 服务商 | 12191 | 25 |

**商家子分类（19个）：**
| 子分类 | node_id |
|--------|---------|
| 开通抖店 | nHuBSnuVnFvA |
| 经营 | nHuBsF8KEaBx |
| 店铺 | nHuBghFfNcrz |
| 商品 | nHuCNQSKTwwp |
| 订单 | nHuBxNp6N4K8 |
| 客服服务 | 11745 |
| 售后 | nHuCNQSKVD14 |
| 达人合作-精选联盟 | 12120 |
| 内容 | nHuBxNp6Nu1x |
| 营销 | nHuDn4WqV8Fc |
| 巨量千川 | nHuCQL3oTL1C |
| 用户 | nHuCNQSKVHsY |
| 资金 | nHuCNQSKVNk2 |
| 电商罗盘 | nHuCQL3oTQsg |
| 商品卡免佣 | nHiyhreBXzee |
| 供应链与物流 | nHSJgtC4oWei |
| 知识产权 | nHT4BoDvnJ6p |
| 电商搜索 | nHb9JVFCZdYR |
| 即时零售功能 | nHzVK93VFRjL |

### API调用模板

```python
import json, os
from urllib.request import urlopen, Request, build_opener, ProxyHandler
import websocket

# 1. 从CDP获取cookies
resp = urlopen('http://127.0.0.1:9222/json')
pages = json.loads(resp.read())
ws_url = [p for p in pages if p['type']=='page'][0]['webSocketDebuggerUrl']
ws = websocket.create_connection(ws_url, timeout=15)
mid = 1
def cdp_call(method, params=None):
    global mid
    msg = {"id": mid, "method": method}
    if params: msg["params"] = params
    ws.send(json.dumps(msg))
    cid = mid; mid += 1
    while True:
        r = json.loads(ws.recv())
        if r.get('id') == cid: return r
result = cdp_call("Network.getCookies", {"urls": ["https://school.jinritemai.com"]})
cookies = result.get('result', {}).get('cookies', [])
cookie_str = '; '.join(f'{c["name"]}={c["value"]}' for c in cookies)
ws.close()

# 2. 调用API
os.environ.pop('http_proxy', None)
os.environ.pop('https_proxy', None)
opener = build_opener(ProxyHandler({}))
req = Request(api_url, headers={
    'User-Agent': 'Mozilla/5.0',
    'Accept': 'application/json',
    'Referer': 'https://school.jinritemai.com/doudian/web/funcs',
    'Cookie': cookie_str
})
resp = opener.open(req, timeout=15)
data = json.loads(resp.read())
```

### 关键陷阱

- **文章详情API返回404** — `/api/eschool/v1/library/article/detail?id=xxx` 需要msToken参数，但当前cookies中没有msToken。CDP拦截网络请求可以看到浏览器发出的请求带msToken参数。**解决方案待研究**。
- **API分页有上限** — 功能中心"商家"分类total=1090，但API只返回前5页（99篇）。需要遍历子分类node_id才能获取完整列表。
- **课程列表API无需msToken** — `/api/eschool/v2/library/lesson/list` 可直接调用，返回500篇课程。
- **菜单树需递归遍历** — 顶层node_id=7237返回4个分类，node_id=11712返回19个子分类，可能还有更深层级。

## 功能中心菜单结构（关键板块）

v5爬虫的菜单ID硬编码在脚本中，关键板块包括：

- **精选联盟**: 12120, 12121(入驻), 12122(达人广场), 12123(招商), 12124(团长)
- **巨量千川**: nHuCQL3oTL1C, nJPTHGAJb1ZD(介绍), nJPZzSjbznJA(商品投放), nJPWC2fJzgEe(直播投放)
- **电商罗盘**: nHuCQL3oTQsg, nHuDrqsRqgJi(商品卡), nHuDpYo67Hp4(搜索), nHuDqBmh6GyH(市场)
- **商家体验分**: nHuBxNp6Mdxi
- **商品卡免佣**: nHiyhreBXzee, nHj3HAR8kQRi(流程), nHj3HAR8kVJC(政策)
- **违规管理**: nHuBxNp6MZ6E
- **申诉中心**: nHuBsF8KEpoQ

## 案例中心爬取（ecomcase，2026-05-08）

### 现状
- 链接收集：332篇（`/mnt/hdd/knowledge/ecomcase_all_links.json`），API显示total=461
- 正文下载：未开始（需用v9爬虫或新脚本）
- ChromaDB入库：未开始

### 案例中心API
- **列表API**: `/api/eschool/v2/ecomcase/list?page=N&page_size=20&order=1`
- **问题**: API返回total=461但list为空（需要学习中心登录态，抖店商家后台Cookie不够）
- **文章详情页不需要登录** — 与规则/功能/课程中心一致，直接访问article URL可看完整内容

### 翻页技术突破
案例中心使用字节跳动auxo分页器（React组件），翻页极其困难：
- JS `.click()` → ❌ 无效
- `dispatchEvent(new MouseEvent)` → ❌ 无效
- React Fiber遍历 → ❌ 无效
- **CDP `Input.dispatchMouseEvent` + `scrollIntoView` + 重新获取坐标** → ✅ 唯一可靠方式

详细技术方案见 browserclaw-bridge skill 的"React SPA翻页"章节。

### 分类标签（从DOM提取）
直播运营、短视频运营、达人合作、商品运营、营销活动、店铺运营、货架场、即时零售

### 下一步
1. 用v9爬虫下载332篇文章正文（`crawl_v9_batch.py`，link.type="ecomcase"）
2. 保存到`/mnt/hdd/knowledge/source_docs/doudian/ecomcase/`
3. ChromaDB增量入库

## 视频采集（v5.3 — 文章视频清单扫描）

### 现状
- API扫描已完成：1749篇文章，232篇含270个视频
- 视频清单存储在 `/mnt/hdd/knowledge/videos/video_manifest.json`
- 每条记录含 article_id, article_name, video_id, video_name

### video_id格式分类
| 前缀 | 数量 | 格式说明 |
|------|------|----------|
| v021/v031/v0d1 | 256 | 字节系CDN视频ID（36位），如 v03197g10001d2mqgenog65vdlb5s830 |
| 短数字ID | 7 | 5-6位数字，如 87898, 101044 |
| 32位hex | 7 | 如 04ed2829..., f579ebc4... |

### 下载方案（关键教训）
**bdvod.ecombd.com直链全部超时，douyinvod.com返回403** — 抖店学习中心视频不是公开直链，静态构造URL行不通。

正确方案：用Playwright打开文章页面，拦截网络请求抓取实际视频CDN地址（带token的播放URL）：
1. `page.on('response')` 监听 `.mp4` 请求
2. 或 `page.on('request')` 捕获视频请求的完整URL
3. 用捕获的URL+cookie批量下载

### 进度检查脚本
```bash
python3 /mnt/hdd/knowledge/scripts/check_manifest_progress.py
```

## 外站内容采集

### 目录结构
```
/mnt/hdd/knowledge/source_docs/external/
├── index.json              # URL→文件路径索引
├── urls_to_collect.json    # 待采集URL列表
├── 知乎/运营实操/           # 按来源+分类存放
├── 搜狐/运营实操/
├── 蝉妈妈/违规避坑/
├── 课堂街/违规避坑/
├── 博客/
└── ...
```

### 采集方法
- 用 `web_extract` 批量采集（3-6个URL一组）
- 知乎反爬较严，多数URL返回Failed to fetch
- 搜狐部分链接404
- 成功采集后清洗为结构化MD，保存到对应来源/分类目录
- 更新 index.json（URL→文件路径映射）

### 当前入库量
6篇外站文章（知乎1/搜狐1/蝉妈妈1/课堂街1/连连1/网易1），覆盖：运营实操、违规避坑

### 待扩展来源
- B站视频转文字（UP主实操教程）
- 小红书笔记
- 微信公众号文章
- 巨量千川投放实操（oceanengine.com）
- 服务市场工具介绍（fuwu.jinritemai.com）
- 家具类目专项规则

## 抖店开放平台（2026-05-10进展）

### 登录信息
- **主账号**: sun66322@163.com（主人的一般网站/开发平台账号，非店铺账号）
- **登录URL**: https://op.jinritemai.com/login
- **登录方式**: 邮箱登录 → 邮箱+密码
- **登录后URL**: https://op.jinritemai.com/sc（解决方案中心）

### 当前状态：企业认证步骤（阻塞中）
登录后进入"商家自研解决方案对接"流程，任务总览0/20：
1. ~~邮箱设置~~ ✅ 已完成
2. **企业认证** ← 当前步骤，需要主人提供：
   - 营业执照照片（三证合一，800x800px以上，PNG/JPG/JPEG，<2MB）
   - 公司名称
   - 统一社会信用代码（18位）
   - 主体类型（默认"企业"）
   - 营业执照有效期
   - 经营地址
   - 客服电话
   - 法定代表人信息（证件类型、证件照片、姓名、身份证号、身份证有效期）
3. 认证审核（1~3个工作日）
4. 账户开通
5. 开户成功

### 后续步骤（认证通过后）
- 应用创建 → 应用开发 → 基础配置 → 场景对接 → 应用上线
- 需要申请API权限：订单、商品、售后等

### Chrome弹窗抑制参数
启动Chrome时必须加以下参数避免干扰自动化：
```
--disable-notifications          # 禁止通知权限请求
--disable-popup-blocking         # 禁止弹窗拦截
--disable-features=TranslateUI   # 禁止翻译提示
--disable-infobars               # 禁止信息栏（"Chrome未正确关闭"等）
```

## 已知缺失内容（待补充）

以下内容在抖店学习中心之外，需要从其他来源补充：
- 巨量千川投放实操教程（oceanengine.com）
- 服务市场工具介绍（fuwu.jinritemai.com）
- 全网无货源运营偏方/技巧（需网络搜索）
- 家具类目专项规则
- 视频课程转文字（270个视频待下载+Whisper转写）

## 陷阱与教训

1. **绝不能凭记忆回答规则问题** — 主人发现我说"体验分低于4.3会限流"（旧版5分制），实际知识库里已是百分制（50-100分）。说错比不说更严重。
2. **没有N8N项目** — 主人提到"N8N项目"但实际从未使用N8N，所有爬虫都是Playwright Python脚本。不要浪费时间搜索N8N。
3. **抓取必须写脚本不能靠AI** — 主人明确要求写Python脚本批量爬取，不要用web_extract等AI工具逐页采集。
2. **v4爬虫的菜单API时序问题** — `page.on('response')` 捕获API响应时，菜单数据可能在 `navigate_and_capture_menu` 检查 `captured_api_data` 之前还没返回。v5的解法是预先探查菜单树，把ID硬编码。
3. **Cookies过期检测** — 爬虫启动时会访问 fxg.jinritemai.com 验证登录，如果跳转到login页面则Cookies已过期。
4. **Playwright输出缓冲** — 后台运行爬虫时stdout可能被缓冲，看不到实时输出。用文件系统变化（`find ... -newer`）来监控进度更可靠。
5. **网络搜索工具不稳定** — hermes_tools.web_search 和 Minimax MCP 搜索都可能出现SSL超时。服务器本身网络是通的（curl百度200），是搜索工具的问题。
6. **markitdown的convert()不接受HTML字符串** — `MarkItDown.convert(html_string, extension="html")` 会把字符串当文件路径，抛FileNotFoundError。正确用法：`md.convert_stream(io.BytesIO(html.encode('utf-8')), extension='.html')`。
7. **markitdown转全页HTML会带导航栏噪音** — 直接把Playwright的`page.content()`传给markitdown，输出会包含导航栏、热搜、登录按钮等无关内容。必须先用JS提取正文区域（article-content / rich-text / main等选择器），再传给markitdown。
8. **v5.1需要venv环境** — markitdown装在 `/mnt/hdd/knowledge/venv/`，必须用 `/mnt/hdd/knowledge/venv/bin/python -u` 运行。`-u` 标志禁用输出缓冲，否则后台运行时看不到log。
9. **markitdown对SPA页面URL无效** — `md.convert_url()` 对抖店学习中心这种SPA（JS动态渲染）返回空内容。必须用Playwright渲染后提取HTML再转MD。
10. **课程中心没有菜单API** — 与规则/功能中心不同，课程中心没有 `/menu/list` API。它用 `/api/eschool/v2/library/lesson/list?page=N&page_size=50` 分页获取课程列表。课程类型通过 `obj_type` 区分：1=图文、2=视频、3=学习计划、4=直播、22=公告。只采图文(1)。
11. **JS fetch分页优于response捕获** — 当API分页简单时，用 `page.evaluate('async () => { const r = await fetch(url); return r.json(); }')` 直接在浏览器上下文调API，比 `page.on('response')` 捕获模式更可靠（无时序问题、可精确控制分页）。v5.2课程中心爬虫就是此模式。
12. **v5.1爬虫课程中心失败原因** — v5.1依赖捕获 `/menu/list` API响应来获取课程分类，但课程中心页面根本不调用此API，导致 `captured_api_data` 为空，跳过整个课程中心。v5.2改用JS fetch直接调lesson/list API解决。
13. **chromadb装在系统Python不在venv** — `pip3 list | grep chroma` 显示chromadb 1.5.5在系统Python，venv里没有。入库脚本必须用 `python3` 运行，不要用 `/mnt/hdd/knowledge/venv/bin/python`。
14. **ChromaDB入库是CPU密集型** — 600+篇文档的embedding计算需要5-10分钟，CPU占用150%+，内存500MB+。后台运行时即使加了 `-u` 标志，stdout也可能长时间无输出（embedding计算期间不产生print），不要误判为卡死。
15. **旧+新数据embedding不一致导致检索质量差** — 如果旧集合（如doudian_rules_zh）和新写入的数据用了不同的embedding函数或版本，query会返回不相关结果。解法：删掉旧集合，用统一脚本全量重建。
16. **ChromaDB get()全量扫描慢** — 对大集合（6000+条）调用 `collection.get(include=[])` 获取所有ID用于增量去重时，可能需要几十秒。如果集合更大，考虑用 `collection.get(where={"source": src})` 按来源分批获取。
17. **DefaultEmbeddingFunction（MiniLM）对中文检索质量极差** — 测试6个中文查询，大部分返回完全不相关结果（如"商品卡怎么提升流量"返回"春节延迟发货规则"）。必须用中文专用模型如 text2vec-base-chinese。
18. **Ollama embed API完全不可用** — snowflake-arctic-embed:335m 和 nomic-embed-text 的 /api/embed 端点都无限挂起（超时120秒无响应）。Ollama serve正常运行、模型已下载，但embed请求就是卡住。不要用Ollama做embedding，改用sentence-transformers直接加载模型。
19. **ChromaDB自定义embedding函数必须实现name()和embed_query()方法** — 否则：
  - 缺 `name()`: `get_or_create_collection()` 抛 `AttributeError: 'XxxEmbedding' object has no attribute 'name'`
  - 缺 `embed_query()`: `collection.query()` 抛 `AttributeError: 'XxxEmbedding' object has no attribute 'embed_query' in query`
  - 正确写法：`class MyEmbedding: def name(self): return "my_model"; def __call__(self, input): ...; def embed_query(self, input): return self(input)`
20. **大杂烩文档（如tips汇总）会霸占检索结果** — "全网偏方技巧汇总"10KB被切成44个chunks，每个chunk含各种关键词，导致它"万能匹配"所有查询。解法：按二级标题拆分为独立章节入库（8个章节而非44个碎片），每个章节主题聚焦。
22. **抖店视频CDN直链不可用** — `bdvod.ecombd.com/{video_id}/mp4/h264/1080p/{video_id}.mp4` 全部超时，`v26-web.douyinvod.com` 返回403。视频播放URL是动态生成的（带鉴权token），不能静态构造。必须用Playwright打开文章页拦截网络请求，捕获实际的 `.mp4` 请求URL才能下载。
23. **web_extract批量采集外站内容** — 可以一次传3-6个URL，但知乎反爬严重（多数返回Failed to fetch），搜狐部分链接404。成功率约30-50%，需要多批次重试。成功采集的内容需要人工清洗为结构化MD（去除广告/导航/重复内容）再入库。
25. **系统自检不能漏掉凤凰系统** — ChromaDB是PersistentClient嵌入式访问，不是HTTP服务。检查localhost:8000会误报"不可达"。正确做法：直接用python3 chromadb.PersistentClient连接/mnt/hdd/knowledge/chromadb/，检查集合和条数。主人明确指出凤凰系统是核心组件，自检必须包含。
26. **video_manifest.json结构** — 键是article_id，值含 status/name/video_count/videos。videos数组中每个元素有 id（video_id）和 name（文件名）。video_id可能是字符串或整数，需要 `str()` 转换。
21. **sentence-transformers装在系统Python** — `pip3 install --break-system-packages sentence-transformers` 安装到系统Python，版本5.4.1。text2vec-base-chinese模型首次加载会从HuggingFace下载（~400MB），之后缓存在 `~/.cache/huggingface/`。
31. **学习中心URL已变更** — 旧路径 `/lei/index` 已废弃，新路径 `/doudian/web/rules`、`/doudian/web/funcs`、`/doudian/web/subject`。旧爬虫的URL可能需要更新。
32. **文章详情页不需要登录** — 即使学习中心首页显示"立即登录"，直接访问 `https://school.jinritemai.com/doudian/web/article/{id}` 也能看到完整内容。这大大简化了爬虫逻辑。
33. **Scrapling DynamicFetcher不能连接已有Chrome CDP** — `DynamicFetcher.fetch(url, cdp_url="ws://...")` 报错"Cannot create context with connected browser"。必须用websocket-client直连CDP获取HTML，再用Scrapling Selector解析。
34. **Scrapling StealthyFetcher对SPA页面无效** — 抖店学习中心是SPA应用，StealthyFetcher.fetch()返回空内容或被重定向到首页。必须用CDP/Playwright渲染后提取HTML。
35. **环境变量http_proxy破坏国内站访问** — 1号Linux设了`http_proxy=http://127.0.0.1:7890`，Scrapling/Playwright会继承代理设置，导致访问抖店等国内站失败。运行爬虫前必须`unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY all_proxy ALL_PROXY`。
36. **ChromaDB重建是CPU密集型长时间任务** — 1935个文件全量重建（text2vec-base-chinese embedding）约需30-60分钟，5切片/秒。后台运行时stdout可能长时间无输出（embedding计算期间），不要误判为卡死。用`ps -p PID`确认进程存活。
37. **ChromaDB Python依赖路径问题** — chromadb和sentence-transformers装在系统Python（`/home/simon/.local/lib/python3.12/site-packages`），但直接`python3 -c "import chromadb"`可能报ModuleNotFoundError。需要`sys.path.insert(0, '/home/simon/.local/lib/python3.12/site-packages')`或确保PYTHONPATH正确。
38. **乱码文件名修复** — 旧爬虫保存的825个文件名是乱码（西里尔字母如`хХЖхо╢`），但文件内容是正常UTF-8中文。修复方法：读取文件第一行`# 标题`提取正确标题，用`os.rename()`重命名。修复脚本核心：`re.match(r'^#\s+(.+)$', first_line).group(1)`。
39. **CDP分页方式** — 功能中心SPA分页不是传统按钮，而是`<li>页码</li>`元素。点击翻页：`document.querySelectorAll('li')`遍历找`innerText.trim() === '2'`的元素并`.click()`，等待2秒后提取新文章链接。每页约10篇新文章。
40. **API文章详情404问题** — `/api/eschool/v1/library/article/detail?id=xxx` 返回404，即使带Cookie也不行。浏览器发出的请求带msToken参数，但cookies中没有msToken。**CDP方式（浏览器导航+提取HTML）仍是唯一可靠的文章内容抓取方式**。
41. **功能中心CDP分页 vs API分页** — CDP分页可收集1040篇（109页），API遍历子分类收集901篇。差异原因：API的"商家"分类total=1090但只返回前5页，需要遍历19个子分类node_id获取完整列表。API方式更快（0.3秒/页 vs 4秒/页），但文章内容抓取仍需CDP。
42. **课程中心API直接可用** — `/api/eschool/v2/library/lesson/list?page=N&page_size=20&complex_order=1` 无需msToken，返回500篇课程（25页×20篇）。这是最可靠的课程链接收集方式。
43. **ChromaDB乱码标题问题** — 如果源文件名是乱码，入库时metadata中的title也会是乱码。修复文件名后需要重建ChromaDB才能解决检索结果显示乱码的问题。doudian_v3重建后23500条。
44. **CDP WebSocket长时间运行必断** — 连续爬取30+分钟后WebSocket连接必然断开（"socket is already closed"），导致批量失败。v7爬虫无重连逻辑，188/366篇失败。**必须用v8自动重连爬虫**（`crawl_v8_reconnect.py`），且分批运行（每批~100篇，跑完重启Chrome再跑下一批）。Chrome崩溃后需清理SingletonLock再重启。
45. **Chrome CDP重启必须清理SingletonLock** — Chrome异常退出后`/home/simon/douDianBrowsers/shop_main/SingletonLock`残留，导致新Chrome实例无法启动。必须`rm -f`后再启动。
46. **课程文章内容可能是图片格式** — 飞书文档（eschool-doc-content-wrapper）渲染为图片，`innerText`和`textContent`都为空。`article-content`元素存在但无文本。这些文章无法通过CDP文本提取，只能OCR或跳过。约38篇课程文章受影响。
47. **ChromaDB重建必须设HF_HUB_OFFLINE=1** — text2vec-base-chinese模型已缓存在`~/.cache/huggingface/`，但重建脚本启动时HuggingFace Hub会尝试连接网络验证，导致`RuntimeError: Cannot send a request, as the client has been closed`。必须`export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1`再运行重建脚本。
48. **CDP爬虫必须分批刷新连接** — 连续爬取30+篇后WebSocket必然断开。v9爬虫每40篇主动关闭并重新连接CDP（`cdp.refresh()`），且检测到连接断开时自动重启Chrome（pkill+重新启动）。这是唯一能长时间稳定运行的方案。
49. **v9爬虫自动重启Chrome逻辑** — `_restart_chrome()`方法：pkill旧进程→等3秒→subprocess.Popen启动新Chrome→等8秒→重新连接CDP。启动参数必须包含`--no-sandbox --disable-gpu --remote-debugging-port=9222 --proxy-pac-url=file:///tmp/direct.pac`等完整参数。
50. **合并多来源链接去重** — 功能中心链接来自多个文件（funcs_all_links.json 1040篇 + funcs_retry3_links.json 188篇 + API 901篇），必须按`id`字段去重后再过滤已抓取的。用`seen_ids = set()`遍历合并。
51. **v7/v8/v9 state文件独立** — 三个版本的爬虫state文件不同（doudian_crawl_v7_state.json / v8 / v9），合并已抓取列表时需要读取所有state文件：`crawled = v7_crawled | v8_crawled | v9_crawled`。
52. **子目录旧数据导致ChromaDB标题乱码** — 旧爬虫在子目录（如`功能中心/nHuCQL3oTQsg/`、`规则专区/`等）中创建的文件名含换行符`\n`和mojibake字符。重建脚本用`md_file.stem`提取标题时，这些乱码文件名被入库。**解决方案：删除子目录中的旧数据**（`find /mnt/hdd/knowledge/source_docs/doudian/ -mindepth 2 -name "*.md" -delete`），只保留根目录文件，然后重建ChromaDB。清理后：rules106+funcs942+courses545+tips1=1594篇，比旧统计（2400+）少但质量更高。

**当前生产数据（2026-05-08）：**
- 源文档：1594篇（rules 106 / funcs 942 / courses 545 / tips 1）
- ChromaDB：doudian_v3，13400条切片（text2vec-base-chinese，768维）
- 资产ID：A0313
53. **UTF-8截断检测假阳性** — 只读文件前200字节检查UTF-8编码有效性时，如果多字节UTF-8字符正好被截断（如3字节字符只读了前2字节），会误报编码异常。**必须用完整文件内容检测编码**，不能只读前N字节。
54. **切换新任务前必须确认方向** — 用户说"XX做完了就开始下一个任务"时，**不要直接埋头深度研究**，应先向用户确认下一个任务的具体方向和期望交付物，再投入研究。本session教训：花费大量工具调用研究影刀SDK，结果用户想要的方向不同，白费功夫。
55. **ChromaDB where_document $contains 对中文搜索不可靠** — `c.get(where_document={"$contains": "影刀"})` 返回0条，但同步日志确认这些文件已入库（14 chunks）。原因可能是ChromaDB Rust后端的字符串匹配对UTF-8多字节字符处理有bug。**搜索中文内容时，应优先用metadata字段过滤（如title/file_path），或用向量query语义搜索，不要依赖where_document的$contains做中文关键词匹配。**

56. **知识库先行原则** — 主人明确纠正：先建好知识库，再给综合分析。不要边研究边给临时结论（等于用未整理的碎片信息做判断）。正确流程：并行抓取+研究 → 整理入库BookStack → 基于完整知识库给综合方案。

57. **BookStack Chapter创建endpoint** — 必须用 `POST /api/chapters`（body含book_id），不是 `POST /api/books/{id}/chapters`（返回405）。详见 `references/bookstack-api-pitfalls.md`。

58. **BookStack localhost不通** — 1号Linux上 `127.0.0.1:8080` connection refused，必须用 `192.168.0.194:8080`。Docker iptables问题，`ss -tlnp` 显示绑定 `0.0.0.0:8080` 但本机loopback不通。

### CDP人类协作模式关键陷阱

22. **print()函数重载+flush冲突** — 自定义 `print()` 函数并在其中调用 `builtins.print(*args, flush=True, **kwargs)` 时，如果外部调用也传了 `flush=True`（如 `print("msg", flush=True)`），Python会报 `TypeError: print() got multiple values for keyword argument 'flush'`。解法：重载函数内用 `kwargs.pop('flush', None)` 先移除调用者传入的flush参数。

23. **Python stdout经SSH `>` 重定向会被缓冲** — 在Windows上用 `start /b pythonw.exe -u script.py > log.txt` 启动时，Python的 `-u` 标志对stdout管道有效，但SSH的 `>` 重定向经过多层缓冲（Python→管道→SSH→本地文件），日志不会实时写入。解法：在Python脚本内自己写文件日志，不用shell重定向。

24. **3号Edge在Session 0（Services会话）** — Edge由 `doudian_manager.py` 的WMI命令启动，运行在Session 0（Services会话）， RDP进去的用户默认在Session 1。窗口不可见，但CDP端口（9224）仍可访问，Playwright可正常操控页面。主人需要RDP进3号才能看到浏览器窗口。

25. **window置顶用PowerShell SetForegroundWindow** — 不能用 `os.system("start /b ...")` 来bring window to front（不起作用）。正确做法：用 `ctypes` 或 PowerShell `Add-Type` 调用Win32 API `SetForegroundWindow` + `ShowWindow(hWnd, 9)`。

26. **Cookie过期时必须保存新Cookie** — 主人手动登录后，必须立即用 `ctx.cookies()` 拿到新cookie并保存到文件，否则下次启动又得重新登录。

27. **`start /b` / `Start-Process -WindowStyle Hidden` + Python文件I/O静默失败** — 通过SSH用`start /b python.exe`或`Start-Process -WindowStyle Hidden python.exe`启动的进程，Python的`open()`写日志文件会静默失败（进程在跑但日志文件不存在或为空）。**唯一可靠方式：SSH前台执行** `ssh 3号 'cd /d C:\tmp && C:\Python311\python.exe -u script.py'`（用terminal background=true后台化）。

28. **CDP Playwright page操作可能永久挂起** — `page.goto()`、`page.evaluate()`在CDP连接的浏览器上可能永远不返回（尤其是页面有弹窗/对话框时）。**必须用`asyncio.wait_for(timeout=...)`包裹所有page操作**，超时后用`await page.goto("about:blank")`恢复page状态再继续。否则整个爬虫会卡死在某一篇文章上。

29. **`launch_persistent_context`复用shop_02 User Data会锁冲突** — doudian_manager.py的Edge已占用shop_02的User Data目录，`launch_persistent_context(user_data_dir=SHOP02_USER_DATA)`会失败。**正确做法：CDP `connect_over_cdp`连接已有Edge，或用独立User Data目录+Cookie注入**。

30. **Windows文件名`[Errno 22] Invalid argument`** — 中文标题含冒号、问号等Windows禁止字符时`open()`报错。`safe_fn()`必须：剥离`\x00-\x1f\x7f`控制字符、处理Windows保留名(CON/PRN/AUX等)、不以点结尾、OSError时fallback用article_id作文件名。

## 系统自检（凤凰系统健康检查）

主人要求系统自检时，凤凰系统是核心组件之一，必须检查。ChromaDB不是HTTP服务，是PersistentClient嵌入式访问，检查localhost:8000会误报不可达。

### 自检命令
```bash
# 1. HDD挂载和磁盘
df -h /mnt/hdd/

# 2. 源文档数量
echo "规则中心:"; find /mnt/hdd/knowledge/source_docs/doudian/rules/ -name "*.md" | wc -l
echo "功能中心:"; find /mnt/hdd/knowledge/source_docs/doudian/funcs/ -name "*.md" | wc -l
echo "课程中心:"; find /mnt/hdd/knowledge/source_docs/doudian/courses/ -name "*.md" | wc -l
echo "Tips:"; find /mnt/hdd/knowledge/source_docs/doudian/tips/ -name "*.md" | wc -l

# 3. ChromaDB集合状态
python3 -c "
import chromadb
from collections import Counter
client = chromadb.PersistentClient(path='/mnt/hdd/knowledge/chromadb')
for c in client.list_collections():
    all_data = c.get(include=['metadatas'])
    sources = Counter(m.get('source','unknown') for m in all_data['metadatas'])
    print(f'集合: {c.name}, 总条数: {c.count()}')
    for s, n in sources.most_common():
        print(f'  {s}: {n}')
"

# 4. ChromaDB数据大小
du -sh /mnt/hdd/knowledge/chromadb/

# 5. 视频清单
python3 -c "
import json
with open('/mnt/hdd/knowledge/videos/video_manifest.json') as f:
    data = json.load(f)
print(f'视频清单: {len(data)} 篇文章含视频')
"

# 6. Cookies有效性
python3 -c "
import json
with open('/mnt/hdd/knowledge/doudian_cookies.json') as f:
    cookies = json.load(f)
print(f'Cookies: {len(cookies)}个')
"
```

### 自检报告模板
```
[凤凰系统（抖店知识库）]
  存储路径:    /mnt/hdd/knowledge/
  磁盘:        X.XG / 916G (X% 使用)
  ChromaDB:    XXXM
  源文档:      规则中心 XXX篇 / 功能中心 XXX篇 / 课程中心 XXX篇 / Tips X篇
  向量库:      doudian_v3, XXXXX条 (funcs XXXX / rules XXXX / courses XXXX / tips X)
  嵌入模型:    text2vec-base-chinese (768维)
  资产ID:      A0313
  视频清单:    XXXX篇文章含视频
  视频下载:    ✗ 未完成（CDN直链超时/403）
```

## 每周定时同步（Cronjob）

**Cronjob ID**: `d5fdaba0986d`
**名称**: 抖店知识库周同步
**时间**: 每周一 08:00
**脚本**: `/mnt/hdd/knowledge/scripts/weekly_sync.py`
**流程**: v9爬虫采集 → ChromaDB增量入库 → BookStack增量同步 → 生成报告

**注意**: 爬虫步骤需要Chrome CDP运行中（端口9222），否则跳过。ChromaDB和BookStack同步不依赖CDP。

**同步标记**: `/mnt/hdd/bookstack/last_sync_marker` — 记录上次同步时间，增量对比新文件

## BookStack Web界面（2026-05-12部署）

主人要求"输入关键词就能搜到相关规则，还能高亮显示匹配的部分，结果保存下来方便以后查"。BookStack部署在1号Linux Docker上，提供Web搜索+浏览界面。

### 访问信息
- **URL**: `http://192.168.0.194:8080`
- **3号桌面快捷方式**: `BookStack.url`（InternetShortcut格式）
- **登录**: `admin@admin.com` / `Yxh6557259`
- **语言**: 中文（zh_CN）

### BookStack结构
- 书架：**抖店知识库**
  - 书：**规则中心**（106篇，3个Chapter）
  - 书：**功能中心**（942篇，19个Chapter）
  - 书：**课程中心**（545篇，11个Chapter）
- 书架外：
  - 书：**AI技术雷达**（Book ID 1632）— InfoRadar自动扫描结果，每周二/五更新
- 总计：**1594篇** Page（抖店） + InfoRadar动态积累

### Docker部署位置
- 配置目录：`/mnt/hdd/bookstack/`
- docker-compose.yml：`/mnt/hdd/bookstack/docker-compose.yml`
- 数据库数据：`/mnt/hdd/bookstack/db/`
- BookStack配置：`/mnt/hdd/bookstack/config/www/.env`
- 导入脚本：`/mnt/hdd/bookstack/import_docs.py`

### API认证
- **Token ID**: `c35cdc1be6b68d11985995b11e4cc3ff`
- **Token Secret**: `41d4c94457d870013d3441edc81762aa1a0b0328b4edb08e25ddc62a12e15a93`
- **Header格式**: `Authorization: Token <token_id>:<secret>`

### API关键端点
```bash
# 搜索（全文+标题）
curl -H "Authorization: Token ID:SECRET" "http://127.0.0.1:8080/api/search?query=违规&page=1&count=20"

# 列出所有书
curl -H "Authorization: Token ID:SECRET" "http://127.0.0.1:8080/api/books"

# 列出所有页面
curl -H "Authorization: Token ID:SECRET" "http://127.0.0.1:8080/api/pages?count=1"
```

### 增量更新流程
当知识库源文档有新增时，用 `import_docs.py` 的增量模式导入到BookStack：
1. 检查源文档变动：`find /mnt/hdd/knowledge/source_docs/doudian/ -name "*.md" -newer /mnt/hdd/bookstack/last_import_marker`
2. 调API获取已有页面列表，对比去重
3. 只导入新增文档
4. 更新marker文件：`touch /mnt/hdd/bookstack/last_import_marker`

### 部署陷阱
1. **LinuxServer BookStack镜像的.env覆盖环境变量** — docker-compose.yml中的环境变量会被 `/config/www/.env` 覆盖。必须修改容器内的 `/config/www/.env` 文件（映射到 `/mnt/hdd/bookstack/config/www/.env`），而不是只改docker-compose.yml。
2. **APP_KEY必须设置** — 首次启动如果没有APP_KEY会500错误。用 `python3 -c "import base64; print('base64:' + base64.b64encode(open('/dev/urandom','rb').read(32)).decode())"` 生成。
3. **MariaDB启动慢于BookStack** — BookStack先启动时连不上DB会500。等DB就绪后 `docker restart bookstack` 即可。
4. **API Token的secret字段需要Bcrypt hash** — 直接往 `api_tokens` 表插明文secret会报"This password does not use the Bcrypt algorithm"。必须用 `docker exec bookstack php -r "echo password_hash('your_secret', PASSWORD_BCRYPT);"` 生成hash再插入。
5. **Docker Hub国内限流** — 需配置 `/etc/docker/daemon.json` 添加国内镜像源（`docker.1ms.run`、`docker.m.daocloud.io`等）。
6. **API认证格式是 `Token id:secret`** — 不是Bearer也不是Basic，是自定义的 `Authorization: Token <id>:<secret>` 格式。

## 巨量千川知识库（Book ID 1640，2026-05-17创建）

- **位置**：抖店知识库书架 → 巨量千川投放知识库
- **Book ID**: 1640
- **内容**：4章节、21页面，覆盖千川基础/策略/超低价玩法分析/综合方案
- **章节**：千川基础与官方文档(1642) / 投放策略与实操(1643) / 超低价高ROI玩法研究(1644) / 综合投放方案(1645)
- **来源**：oceanengine.com官方帮助中心 + 网络搜索研究

## 参考文档

- [Playwright + markitdown SPA爬取模式](references/playwright-markitdown-spa-crawling.md) — 通用SPA页面爬取的代码模板和陷阱清单
- [CDP人类协作爬取模式](references/cdp-human-in-the-loop.md) — 验证码/登录时人类介入的CDP控制方案（蜂鸣+置顶+Cookie保存）
- [1号Linux CDP+Scrapling爬取模式](references/cdp-scrapling-crawling.md) — 1号Linux本地CDP+Scrapling Selector方案，无需3号Windows
- [API端点与爬取会话记录](references/api-endpoints-and-crawling.md) — 学习中心完整API端点、msToken问题、CDP分页技术、乱码修复
- [ChromaDB入库脚本说明](references/chromadb-import-scripts.md) — 全量/增量入库脚本设计、参数、验证方法
- [视频下载方案](references/video-download-approach.md) — video_id格式分类、已验证失败的CDN直链方案、Playwright拦截方案
- [BookStack部署与导入](references/bookstack-deployment.md) — Docker部署、API认证、批量导入脚本、增量更新流程
- [BookStack API踩坑记录](references/bookstack-api-pitfalls.md) — Chapter创建endpoint(不是/books/{id}/chapters!)、localhost不通需用LAN IP、书架关联两步法
- [凤凰系统自检脚本](scripts/phoenix-health-check.sh) — 一键健康检查脚本
