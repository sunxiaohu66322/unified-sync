---
name: "luban-hermes-memory-bridge"
description: Hermes 记忆体系 → 鲁班（Claude Code）单向知识注入。将 Hermes 高价值记忆同步到 Claude Code 所有项目级 CLAUDE.md，让鲁班在任意项目下工作时自动读取 Hermes 的教训和主人偏好。单向，不双向同步。
version: 2.0.0
author: Hermes Agent
tags: [luban, hermes, memory, claude-code, integration]
metadata:
  hermes:
    type: workflow
    domain: memory-integration
---

# Hermes → 鲁班 记忆桥接 v2

## 背景

Claude Code（鲁班）和 Hermes 是两个独立的 AI Agent：
- **Hermes**：主脑，指挥官，记忆体系完善（2000+条活跃记忆）
- **鲁班**：执行者，Claude Code，在 `~/.claude/projects/` 下各项目有独立工作空间

问题：鲁班不知道 Hermes 的历史教训，主人需要反复解释同一偏好。

## 核心原则

**单向注入，不双向同步**。原因：
1. 记忆本该分层隔离——Hermes 全局 vs 鲁班项目级
2. 双向同步引入一致性风险
3. 鲁班低质量推理可能污染主人记忆
4. 过度共享 = 两个 AI 互相干扰

## 当前架构（v2，2026-05-15 起生效）

```
Hermes Memory Steward (steward.db)
        │
        ▼
sync_claude_md.py（同步脚本）
        │
        ├── 提取高价值记忆（correction/preference/project ≥9分）
        ├── 生成统一 CLAUDE.md 模板（~6KB）
        └── 注入到所有活跃项目目录
                │
                ▼
~/.claude/projects/<slug>/.claude/CLAUDE.md × 47个项目
```

**关键组件**：
- **同步脚本**：`~/.hermes/scripts/sync_claude_md.py`（11896字节）
- **Cronjob**：`9806fd2d2565`，每周一凌晨3点自动执行
- **日志**：`~/.hermes/logs/memory-bridge-sync.log`

## 注入内容

从 Hermes 记忆体系中提取，生成统一 CLAUDE.md 模板（~6KB）：

1. **⛔ 主人铁律**：交付验证、任务处理、记忆、代码修改、决策五类铁律
2. **🚨 历史死胡同**：8个已付出代价的死胡同教训（守卫自锁、方案论证、不搜先做、MCP超时、配置未验证、读写不同步、字段名未同步、xfyun上限）
3. **🔧 主人偏好**：决策风格、效率敏感、日志要求、语音纠错、反谄媚
4. **🏗️ 项目关键路径**：memory-steward/plugins/luban/phoenix 等核心目录
5. **🔑 当前项目状态**：模型体系、鲁班路由、记忆系统、抖店业务
6. **⚠️ 环境注意事项**：3号Windows、SMB、缓存、BookStack

**注意**：
- 总长度控制在 6000 字符左右（Claude Code 对 CLAUDE.md 有最佳效果长度要求）
- 不要注入所有记忆，只注入"鲁班必须知道"的内容
- 主人账号信息标注"禁止硬编码"

## Claude Code 项目目录路径规范

Claude Code 用自己的 projects 目录：

```
~/.claude/projects/<slugified-path>/
```

slugified-path 规范：
- `/home/simon/.hermes` → `-home-simon--hermes`
- `/home/simon/SimonApp` → `-home-simon-SimonApp`

注入目标路径：
```
~/.claude/projects/<slug>/.claude/CLAUDE.md
```

**注意**：Claude Code 还有全局 CLAUDE.md：
- `~/.claude/CLAUDE.md` — 全局，所有项目（157行，手动维护）
- `~/.claude/projects/<slug>/.claude/CLAUDE.md` — 项目级，由同步脚本自动生成

## 操作步骤

### 手动同步（一次性）

```bash
# 完整同步
python3 ~/.hermes/scripts/sync_claude_md.py

# 预览模式（不实际写入）
python3 ~/.hermes/scripts/sync_claude_md.py --dry-run
```

### 自动同步（已配置）

Cronjob `9806fd2d2565`，每周一凌晨3点自动执行。
- 下次运行：2026-05-18T03:00:00+08:00
- 日志：`~/.hermes/logs/memory-bridge-sync.log`

### 活跃项目判定

同步脚本自动扫描 `~/.claude/projects/` 下的目录：
- 30天内有会话记录（.jsonl 文件）
- 至少1个会话
- 按最近活跃时间排序

当前活跃项目数：47个

## 同步脚本工作流程

1. **提取记忆**：从 `steward.db` 提取 correction/preference/project 类，importance≥9
2. **生成 CLAUDE.md**：硬编码模板（铁律+死胡同+偏好+路径+状态+环境），日期自动更新
3. **扫描项目**：遍历 `~/.claude/projects/`，找30天内活跃的
4. **注入**：覆盖写入各项目 `.claude/CLAUDE.md`
5. **日志**：记录注入/跳过/错误数量

## 历史清理（2026-05-15 完成）

- ✅ `~/.claude/memory_bridge.sh` — 已删除（旧API桥接方式）
- ✅ `~/.openclaw/`（8.2GB）— 已移至 `/mnt/hdd/archive/openclaw-retired-20260515/`
- ✅ `memos-local.db` — 已备份到 `/tmp/openclaw_memos_backup.db`
- ✅ SimonApp CLAUDE.md — 已移除旧 OpenClaw 引用

## 局限性

- CLAUDE.md 由脚本自动生成，Claude Code 对其中内容的遵循度有限（约 60-70%）
- 更强约束需依赖 error-deep-memory 的三层防御（pre_llm_call/pre_tool_call/transform_tool_result）
- 主人铁律最重要的仍需写入 Hermes 守卫插件，而非只靠 CLAUDE.md
- 同步脚本模板内容是硬编码的，新增教训需手动更新 `generate_claude_md()` 函数

## 相关文件

- 同步脚本：`~/.hermes/scripts/sync_claude_md.py`
- 记忆源：`~/.hermes/memory-steward/data/steward.db`
- 错误教训源：`~/.hermes/plugins/error-deep-memory/error_constraints.db`
- 全局 CLAUDE.md：`~/.claude/CLAUDE.md`
- 项目级 CLAUDE.md：`~/.claude/projects/<slug>/.claude/CLAUDE.md` × 47
- 同步日志：`~/.hermes/logs/memory-bridge-sync.log`
- Cronjob ID：`9806fd2d2565`
- OpenClaw 归档：`/mnt/hdd/archive/openclaw-retired-20260515/.openclaw/`
