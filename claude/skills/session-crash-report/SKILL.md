---
name: session-crash-report
description: 查询对话ID及详情——输出对话ID、进展、报错信息。触发词：查对话、查ID、对话报错、查进度
---

# 对话历史查询

查询之前的对话信息，输出完整的ID、进展、报错详情。

**注意：此skill只能在正常对话中使用。报错的对话里API通道已断，任何skill都无法执行。**

## 触发条件

- 用户说"查对话"、"查ID"、"对话报错"、"查进度"、"session report"

## 执行命令

**立即执行**，不要解释：

```bash
PYTHONIOENCODING=utf-8 python ~/.claude/skills/session-crash-report/session_query.py [ID]
```

- 提供了ID就加参数（如 `0e46050f`），支持前缀匹配
- 没提供ID就不加参数，列出所有最近对话

## 输出后

整理为中文报告，给出恢复建议：

- **报错对话**: `claude --resume <ID> --fork-session` 或开新对话带入关键信息
- **正常对话**: `claude --resume <ID>` 直接恢复
- **超大对话(>5MB)**: 提醒可能再次触发API限制