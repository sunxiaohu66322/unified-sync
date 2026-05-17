# AIHOT平台调研笔记

## 平台概览
- **名称**：AIHOT（AI热点监控平台）
- **作者**：数字生命卡兹克（自媒体博主）
- **网址**：https://aihot.virxact.com/
- **Agent接入页**：https://aihot.virxact.com/agent
- **开源项目**：ai-news-radar → learnnprompt.github.io/ai-news-radar/
- **特点**：3年打磨，168个精选信源，DeepSeek预筛+AI评分+事件聚类

## 接入方式（3种）

### 1. Skill接入
- 仓库：github.com/KKKKhazix/khazix-skills
- 专为Claude Code/Cursor设计
- Hermes不直接兼容，需改造

### 2. RSS接入 ⭐ 推荐
- 最稳定，不依赖特定Agent框架
- AIHOT已做168源预筛
- 可直接用Python脚本抓取
- **具体RSS URL待确认**（需访问Agent接入页获取）

### 3. API接入
- 可能需要API Key
- 可能有频率限制
- 数据格式待确认

## 信源分级
- **T1**：顶级信源（最高质量）
- **T1.5**：次顶级
- **T2**：辅助信源

## AI筛选机制
1. DeepSeek模型预筛
2. 多维度AI评分
3. 事件聚类（避免重复报道）
4. 人工反馈机制

## 伯乐Skill（更上游的信源管理）
- 仓库：github.com/LearnPrompt/ai-news-radar
- 功能：判断信源值不值得追更、会不会重复、怎么接入最稳定
- 支持9类信源类型，默认22个信息源
- 7天观察期验证信源稳定性
- 特殊源处理：X需API Key、日报需邮箱订阅、付费API限频
- **不选伯乐的原因**：Claude Code专用、Hermes不兼容、我们的二次过滤更精准

## 主人需求映射
AIHOT的168源中，主人只关心：
1. Agent/MCP/Hook技术 → 对应AIHOT的"Agent"和"开发工具"分类
2. 电商AI工具 → 对应"应用"分类，需二次筛选
3. 写作/效率工具 → 对应"生产力"分类
4. 可落地技术 → 需AI过滤层判断"是否有落地路径"

## 下一步
- [ ] 访问Agent接入页确认RSS URL格式
- [ ] 测试RSS数据结构和字段
- [ ] 设计info_radar.py统一采集脚本
