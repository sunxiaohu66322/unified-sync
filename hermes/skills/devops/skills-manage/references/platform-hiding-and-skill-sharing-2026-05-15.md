# 平台隐藏与技能共享分析（2026-05-15）

## 操作记录

### 1. 平台隐藏

原始状态：56个平台（coding类50+ + lobster类6），全部 is_enabled=1。

操作：
```bash
cp ~/.skillsmanage/db.sqlite ~/.skillsmanage/db.sqlite.bak.before-hide
sqlite3 ~/.skillsmanage/db.sqlite "UPDATE agents SET is_enabled = 0; UPDATE agents SET is_enabled = 1 WHERE id IN ('hermes', 'claude-code', 'codex', 'opencode', 'central');"
```

结果：只保留5个平台，其余51个隐藏。

### 2. 技能分布统计

| 平台 | 技能数 | 目录结构 |
|------|--------|----------|
| Hermes | ~110 | 两层分类（ai/, devops/, ecommerce/ 等） |
| Claude Code | ~102 | 一层扁平（含 gsd-* 系列） |
| Central Skills | 2 | 一层扁平 |

### 3. 已有 symlink 共享

Claude Code 目录中已有3个 symlink：
- `deepseek-adversary → ~/.hermes/skills/ai/deepseek-adversary`
- `find-skills → ~/.agents/skills/find-skills`
- `karpathy-guidelines → ~/.agents/skills/karpathy-guidelines`

### 4. 共享可行性结论

- Symlink 硬共享是安全的（项目本身设计如此）
- 纯知识型技能可以共享
- 工具依赖型技能不能共享（Hermes/Claude Code 工具集不同）
- 判断标准：SKILL.md 中是否引用了特定工具名

### 5. 关键代码路径

- 侧边栏过滤：`src/components/layout/Sidebar.tsx` → `isEnabledInstallTargetAgent(a)`
- 过滤逻辑：`src/lib/agents.ts` → `isInstallTargetAgent() && agent.is_enabled`
- Symlink 创建：`src-tauri/src/commands/linker.rs` → `create_symlink()` + `batch_install_to_agents()`
- 技能导入：`src-tauri/src/commands/discover.rs` → `import_discovered_skill_to_platform()`