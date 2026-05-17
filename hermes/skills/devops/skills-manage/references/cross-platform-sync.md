# 跨平台技能同步（Linux管理Windows技能）

## 场景
在Linux端运行Tauri应用，但需要同时管理Windows端的技能。

## 方法：sshfs挂载 + 数据库灌入

### 1. 挂载Windows目录

```bash
# 确保 /etc/fuse.conf 有 user_allow_other
sudo sed -i 's/#user_allow_other/user_allow_other/' /etc/fuse.conf
sudo mkdir -p /mnt/win-skills && sudo chown simon:simon /mnt/win-skills
sshfs administrator@192.168.0.107:"C:/Users/Administrator" /mnt/win-skills -o allow_other
```

### 2. 添加Windows平台agent

```sql
INSERT OR REPLACE INTO agents 
  (id, display_name, category, global_skills_dir, icon_name, is_detected, is_builtin, is_enabled) 
VALUES 
  ('win-openclaw', 'OpenClaw (Windows)', 'lobster', '/mnt/win-skills/.openclaw/skills', 'openclaw', 1, 0, 1),
  ('win-central', 'Central Skills (Windows)', 'central', '/mnt/win-skills/.agents/skills', 'central', 1, 0, 1);
```

### 3. 扫描并灌入技能（Python脚本要点）

```python
# 扫描SKILL.md的目录结构有两种：
# 1. 扁平结构：.openclaw/skills/brave-web-search/SKILL.md
# 2. 分类结构：.hermes/skills/ai/course-correct-system/SKILL.md

# 解析YAML frontmatter获取name和description
import re
match = re.match(r'^---\s*\n(.*?)\n---', content, re.DOTALL)

# 插入skills表
# is_central: central/wins-central为1，其他为0
# source: 平台ID（如"hermes", "win-openclaw"）

# 插入skill_installations表
# link_type: 检查os.path.islink()判断symlink还是copy
# Windows端技能通过sshfs挂载的标记is_read_only=1

# 插入agent_skill_observations表（Tauri UI依赖此表显示技能列表）
```

### 4. 重启Tauri应用读取新数据

```bash
pkill -f "skills-manage"
sleep 2
DISPLAY=:1 /mnt/hdd/projects/skills-manage/src-tauri/target/debug/skills-manage &
```

## 注意事项

- sshfs挂载是临时的，重启后需重新挂载
- Windows端技能标记为read-only（通过sshfs无法写入）
- 数据库灌入后Tauri应用需要重启才能看到变化
- `builtin_agents()` 函数在 db.rs 中定义了所有内置平台，自定义平台（win-*）需要手动INSERT

## 2026-05-08 实际灌入结果

| 平台 | 技能数 | 路径 |
|------|--------|------|
| hermes (Linux) | 119 | ~/.hermes/skills |
| claude-code (Linux) | 104 | ~/.claude/skills |
| openclaw (Linux) | 3 | ~/.openclaw/skills |
| central (Linux) | 2 | ~/.agents/skills |
| win-openclaw | 11 | /mnt/win-skills/.openclaw/skills |
| win-central | 4 | /mnt/win-skills/.agents/skills |
| **总计** | **238** | |
