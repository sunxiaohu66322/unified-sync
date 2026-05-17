---
name: info-radar
version: 2.0
description: InfoRadar统一信源引擎 — AIHOT+YouTube+博客多源采集，动态兴趣过滤(80%核心+20%探索)，DeepSeek二次筛选，Telegram推送精华，BookStack知识库存储
trigger: 当需要扫描AI技术信源、查看AI热点、运行InfoRadar、查询AIHOT时
---

# InfoRadar — 统一信源引擎

## 功能
整合3个数据源，用动态兴趣模型过滤，只推送跟你相关的AI技术精华，并自动存入BookStack知识库。

## 数据源
1. **AIHOT API** (aihot.virxact.com) — 168源AI热点，精选+分类+关键词搜索
2. **YouTube RSS** — 9个S+A级AI博主频道（Karpathy、Cole Medin等）
3. **博客RSS** — 6个S+A级AI博主博客（Simon Willison、noonafter等）

## 核心机制
- **动态兴趣引擎**：从最近对话自动提取兴趣点，不写死分类
- **80/20分配**：80%核心兴趣 + 20%探索发现（防信息茧房）
- **DeepSeek二次过滤**：按动态profile筛选，标注🔥核心/💡探索
- **黑名单排除**：图片生成模型、纯新闻、用不到的模型发布、机器人玩具等
- **BookStack自动存储**：每次扫描结果按日期写入知识库，可检索调取

## 两种使用模式

### 模式1：实时查询（AIHOT Skill）
用户直接问"今天AI圈有什么"、"最近AI动态"→ 直接curl AIHOT API返回结果。
详见 [AIHOT API参考](references/aihot-api.md)

### 模式2：定时扫描+存储（InfoRadar Cronjob）
每周二/五 9:00自动跑，采集→过滤→推送→存BookStack。
这是知识积累的主力模式。

## 运行
```bash
cd /home/simon/.hermes/blog-scanner
DEEPSEEK_API_KEY=$(grep DEEPSEEK_API_KEY /home/simon/.hermes/.env | cut -d= -f2) python3 info_radar.py
```

脚本执行5步：构建兴趣画像 → 采集信源 → DeepSeek过滤 → 生成通知 → 写入BookStack

## 输出文件
- `info_radar_notification.md` — Telegram推送内容
- `info_radar_output.json` — 完整过滤结果
- `info_radar_state.json` — 扫描状态
- `interest_profile.json` — 当前兴趣画像

## Cronjob
- Job ID: `049d0a22b0a2`
- Schedule: 每周二/五 9:00
- Deliver: origin（推送到触发对话）

## BookStack知识库存储
- Book ID: 1632 "AI技术雷达"
- 每次扫描按日期创建Chapter，核心/探索各一个Page
- 访问：http://192.168.0.194:8080 → AI技术雷达
- 搜索：`doudian_kb_tool.py "关键词" --mode bookstack`
- 详见 [BookStack API参考](references/bookstack-api.md)

## 记忆策略（三层存储）
- **BookStack**：新闻全文存储，可检索，不占记忆空间
- **Hermes记忆**：只存提炼后的技术事实（如"Claude Code支持并行代理"而非"5月12日Claude Code更新"）
- **行动结果**：看到新功能→实际升级了→这个升级结果才值得存记忆

铁律：信息→知识→行动→记忆。不是所有信息都值得记忆，只有经过行动验证的信息才配进入记忆。

## 兴趣画像
编辑 `interest_profile.json` 可手动调整：
- `core_topics`：核心兴趣（Agent架构、MCP、Claude Code、抖店自动化、AI写作、编程工具）
- `explore_topics`：探索发现（新型AI工作流、跨领域灵感、AI创业、TikTok电商）
- `blacklist`：排除项（图片生成、纯新闻、用不到的模型发布、机器人玩具）

## 已整合的旧Cronjob
以下Cronjob已暂停，功能由InfoRadar统一接管：
- `ca585e0931fe` YouTube博主频道监控（已暂停）
- `049a195f6903` 博主知识扫描器（已暂停）

## AIHOT API速查
- 精选条目：`GET /api/public/items?mode=selected&take=50`
- 按分类：`category=ai-models|ai-products|industry|paper|tip`
- 关键词搜索：`q=OpenAI`（server-side，覆盖全池）
- 时间窗：`since=ISO-8601`（最长7天）
- UA必须带浏览器UA（否则403）
- 完整API文档见 [AIHOT API参考](references/aihot-api.md)

## 陷阱
1. **AIHOT API必须带浏览器UA** — 默认curl UA会被403
2. **BookStack写入必须绕过代理** — 用 `ProxyHandler({})` 否则本地请求走代理失败
3. **BookStack认证格式是 `Token id:secret`** — 不是Bearer也不是Basic
4. **DeepSeek过滤需要DEEPSEEK_API_KEY环境变量** — 从 `/home/simon/.hermes/.env` 读取
5. **YouTube RSS有时返回空** — 频道可能没有新视频，不是bug
6. **AIHOT items API since最长7天** — 需要更早内容走 `/api/public/daily/{date}`
7. **鲁班拦截.py文件修改** — info_radar.py修改必须通过 `luban.write_code()`