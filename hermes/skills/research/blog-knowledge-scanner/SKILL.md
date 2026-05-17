---
name: blog-knowledge-scanner
version: 2.0
description: 信息雷达 — 多源AI技术信源采集+AI过滤+知识提取，只推送主人真正需要的内容
trigger: 当需要扫描信源、运行知识提取、配置AIHOT接入、或讨论信源筛选方案时
---

# 信息雷达（原博主知识扫描器）

## 功能
多源AI技术信源采集 → AI偏好过滤 → 知识提取 → Telegram推送。只推送主人真正需要的内容。

## 主人内容偏好（过滤铁律）

### ✅ 必须保留的4类
1. **智能体性能提升** — Agent/MCP/Hook/上下文工程/工作流工程化
2. **能直接用的技术** — 落地可执行的实践，不是理论
3. **赚钱相关** — 抖店自动化、电商AI工具、无货源模式优化
4. **写作/效率工具** — AI写作辅助、小说创作工具、工作生活效率提升

### ❌ 必须过滤掉的
- 通用AI新闻（谁发布了什么、行业动态）
- 模型发布新闻（新模型上线、参数更新）
- 图片生成模型（Stable Diffusion、Midjourney等）
- 机器人/聊天玩具（语音助手、陪伴机器人）
- 纯理论研究（无落地路径的论文）

## 信源架构（三层漏斗）

### 第一层：信源采集
| 数据源 | 方式 | 规模 | 状态 |
|--------|------|------|------|
| AIHOT | RSS/API | 168个T1/T1.5/T2信源 | 🔲 待接入 |
| YouTube博主 | RSS Feed | 9个频道 | ✅ 已实现 |
| 博客博主 | RSS | 6个博客 | ✅ 已实现 |

### 第二层：AI过滤
- 引擎：DeepSeek API（已有）
- 输入：第一层采集的所有条目
- 规则：按上述4类偏好过滤
- 输出：仅保留相关条目+推荐理由

### 第三层：推送+落地
- Telegram推送（只推精华，无干货静默）
- 自动提取可执行知识点
- 对接鲁班落地实施

## AIHOT平台接入（待实施）

**平台**：https://aihot.virxact.com/
**Agent接入页**：https://aihot.virxact.com/agent
**接入方式**：3种（Skill/RSS/API）→ 选RSS最稳定
**信源分级**：T1（顶级）> T1.5 > T2（辅助）
**预筛机制**：DeepSeek模型预筛+多维度AI评分+事件聚类去重
**卡兹克Skill仓库**：github.com/KKKKhazix/khazix-skills
**伯乐Skill（信源管理）**：github.com/LearnPrompt/ai-news-radar

### 为什么选RSS不选伯乐Skill
1. 伯乐Skill是给Claude Code设计的，Hermes不直接兼容
2. AIHOT的RSS已经做了168源预筛，够用
3. 我们的二次过滤比伯乐更精准（只针对主人4类需求）

详见 → `references/aihot-platform-research.md`

## 实施路线图
1. 🔲 确认AIHOT RSS/API地址和数据格式
2. 🔲 改造youtube_monitor.py → 统一info_radar.py
3. 🔲 加DeepSeek过滤层（4类偏好prompt）
4. 🔲 配置Cronjob定时执行+Telegram推送

## 博客信源 — RSS
| 博主 | URL | 核心关注 |
|------|-----|----------|
## 博客信源 — S级（必扫）
| 博主 | URL | 核心关注 |
|------|-----|----------|
## 博客信源 — A级（选扫）
## YouTube信源 ✅ 已实现
| 博主 | Channel ID | 核心关注 |
|------|------------|----------|
| Andrej Karpathy | UCPk8m_r6fkUSYmvgCBwq-sw | LLM架构、神经网络、NLP |
| Cole Medin | UCMwVTLZIRRUyyVrkjDpn4pA | AI Agent架构、MCP实践 |

**S级频道**：
| 博主 | Channel ID | 核心关注 |
|------|------------|----------|
| Corbin Brown | UCJFMlSxcvlZg5yZUYJT0Pug | AI编程工具（Cursor、Claude Code） |
| AI Luke | UCoaAe6ighxrzJuHeFPAlCeA | Claude Code实操 |
| Nate Herk | UC2ojq-nuP8ceeHqiroeKhBA | AI自动化、n8n工作流 |
| Sabrina Ramonov | UCiGWNa6QK6CiKPvv5-YPv8g | AI prompts、Agent系统 |
| Matt Wolfe | UChpleBmo18P08aKCIgti38g | AI工具评测、新闻 |
| GosuCoder | UCQd9wpBDkfQxqxGIBko2fKg | AI编程工具对比 |
| Mark Kashef | UCHkzp52CldSPZqU5T49mOnA | AI Agent、多步提示 |

**运行**：
```bash
python3 /home/simon/.hermes/blog-scanner/youtube_monitor.py
```

**输出文件**：
- `/home/simon/.hermes/blog-scanner/new_videos.json` — 新视频列表
- `/home/simon/.hermes/blog-scanner/youtube_last_scan.json` — 上次扫描状态
- `/home/simon/.hermes/blog-scanner/youtube_weekly_prompt.txt` — 知识提取prompt

## 使用方法

### 手动扫描
```bash
python3 /home/simon/.hermes/blog-scanner/scan.py
```

### 查看扫描结果
- 新博文列表：`/home/simon/.hermes/blog-scanner/new_posts.json`
- 上次扫描状态：`/home/simon/.hermes/blog-scanner/last_scan.json`
- 每周prompt：`/home/simon/.hermes/blog-scanner/weekly_prompt.txt`

### 更新博主名单
编辑 `/home/simon/.hermes/blog-scanner/blogger_list.json`，添加新博主：
```json
{
  "S": [...],
  "A": [
    ...,
    {
      "name": "新博主名",
      "url": "https://example.com/blog/",
      "tags": ["claude-code", "agents"],
      "focus": "关注方向"
    }
  ]
}
```

### 自动扫描（Cronjob）
- 已配置：每周一9:00自动运行
- 推送到：Telegram
- Job ID：049a195f6903

## 已提取的优化（不要重复建议）
1. Hook字段名修复（updatedInput/permissionDecision）
2. Hook链式覆盖→unified-bash-guard.sh
3. 鲁班MCP输出清洗（_cleanup_output）
4. Agent类型路由（agent-type-routing skill）
5. /handoff跨session续接
6. Compaction后知识重载
7. Tool schema required字段
8. Context rot管理（context-rot-guard skill）

## 重点关注方向
- Claude Code Hook开发（字段名、链式覆盖）
- MCP封装实践（输出清洗、Tools>Resources）
- Agent类型分类（Explore/Plan/general）
- 上下文工程（最小高信号token、Compaction策略）
- 知识文件管理（创建工作流、大小管理、演进模式）

## 约束
- 不需要微信集成
- 不引入新LLM provider
- 核心目标：抖店电商运营自动化