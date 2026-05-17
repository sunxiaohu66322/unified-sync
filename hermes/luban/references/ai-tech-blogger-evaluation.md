# AI技术博主知识源评估

对Hermes+Claude Code系统优化有持续价值的博主/资源，按S/A/B/C分级。

评估标准：对Hermes优化(context压缩/token/记忆/Agent编排) + 对Claude Code鲁班优化(Hooks/MCP/Skills/工作流) + 内容深度 + 可提取性 + 持续性

---

## S级：必须关注，可直接提取优化点

### 1. noonafter (noonafter.cn + 博客园)

- 全网唯一对Claude Code做抓包逆向分析的博主
- **已提取**：Hook协议字段名陷阱(updatedInput vs modifiedToolInput)、链式覆盖问题、System Prompt逆向、MCP输出清洗策略
- 详见 `references/claude-code-hook-pitfalls.md`
- 博客：https://www.cnblogs.com/noonafter/ 和 https://noonafter.cn/
- 更新频率：2026年3月密集更新，6篇高质量文章

### 2. Sankalp Shubham (sankalp.bearblog.dev)

- 6个月Claude Code重度使用，1.5M tweet impressions
- **可提取**：
  - 5种Agent类型定义（general-purpose/Explore/Plan/guide/statusline）→ Hermes Agent分类借鉴
  - /handoff命令设计（保存会话状态→kill→新session）→ 解决抖店长任务跨session续接
  - Compaction时机策略（60%时compact复杂任务）→ 优化上下文压缩阈值
  - Sub-agent scratchpad模式 → 子代理用scratchpad记录中间结果，避免主context污染
- 博客：https://sankalp.bearblog.dev/
- 代表作：https://sankalp.bearblog.dev/my-experience-with-claude-code-20-and-how-to-get-better-at-using-coding-agents/

### 3. Anthropic Engineering Blog

- 官方出品，权威性最高
- **可提取**：
  - "最小高信号token集"原则 → 验证我们现有优化是否符合
  - Tool设计4原则（自包含、token高效、参数无歧义、功能最小重叠）→ 审查鲁班MCP工具定义
  - Just-in-time vs Pre-inference检索策略 → Hermes应该用hybrid策略
  - Tool result clearing最佳实践 → MCP返回结果精简
- 博客：https://www.anthropic.com/engineering/
- 代表作：https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents

---

## A级：高价值，值得定期扫描

### 4. Thomas Landgraf (Medium @tl_99311)

- 专注Context Engineering，深度思考型
- 关注方向：知识文件创建工作流（Deep Research→知识文档）→ 可用于创建"抖店违规修复知识库"
- 代表作："Context Engineering for Claude Code: Mastering Deep Technical Knowledge"
- 注意：Medium部分付费

### 5. Cole Medin (YouTube @ColeMedin + contextstudios.ai)

- 做Archon（Agent编排器）+ Second Brain
- 关注方向：Progressive Disclosure实现、多Agent编排思路
- GitHub：https://github.com/ColeMedin
- 注意：偏内容创作场景，需筛选性借鉴；视频为主提取成本高

### 6. Nate Herk (YouTube @nateherk, 725K subscribers)

- Claude Code深度教程（10+小时课程）
- 关注方向："100+ Skills"评测系列——可能发现抖店场景适用的Skills
- 注意：几乎全是视频，无法直接抓取；偏入门到中级

---

## B级：中等价值，偶尔看看

### 7. Guangzheng Li (guangzhengli.com)
- MCP终极指南质量极高，但我们已过入门阶段
- 关注MCP协议重大更新时跟进
- YouTube/B站也有视频版

### 8. 辉火云 (huo15.com)
- Claude Agent SDK架构分析有深度
- 如果未来从鲁班MCP迁移到Agent SDK，价值提升

### 9. Claude中文社区 (claudecn.com + ccclub.club)
- 中文文档持续更新，适合当"字典"查
- AGENTS.md完全指南有参考价值

### 10. knqiufan (博客园)
- 综合指南型，深度一般

---

## C级：低价值，不推荐投入时间

### 11. 歸藏 (guizang.ai) — 偏宏观资讯，缺乏可落地技术细节
### 12. 马克的技术工作坊 — 视频教程型，偏入门
### 13. Tech With Tim — 入门级教程
### 14. Context Studios — 与Cole Medin重叠

---

## 扫描频率建议

| 频率 | 对象 | 关注内容 |
|------|------|---------|
| 每周 | noonafter | 新的Hook/MCP逆向文章 |
| 每两周 | Sankalp | 新的Claude Code工作流文章 |
| 每月 | Anthropic Blog | 新的context engineering指南 |
| 每月 | Thomas Landgraf | 知识文件工作流新文章 |
| 每两月 | Cole Medin GitHub | second-brain-skills更新 |
| 按需 | AICodeKing YouTube | 新的AI Agent工具评测 |

## 与blogwatcher-cli集成

可以用blogwatcher-cli订阅以下博客的RSS：
```bash
blogwatcher-cli add "noonafter" https://www.cnblogs.com/noonafter/
blogwatcher-cli add "Sankalp" https://sankalp.bearblog.dev/blog/
blogwatcher-cli add "Anthropic Engineering" https://www.anthropic.com/engineering/
blogwatcher-cli add "Guangzheng Li" https://guangzhengli.com/
blogwatcher-cli add "辉火云" https://www.huo15.com/
```
