---
name: "course-correct-system"
description: "纠偏监督系统——四层防御防止Agent跑偏。Plugin实时拦截+Cronjob心跳监督+执行纪律+Git回滚。"
---

# 纠偏监督系统 (Course-Correct System)

## 概述

防止Hermes Agent在任务执行中跑偏（过度工具调用、反复修改同一文件、连锁修改等）。
四层防御体系，从秒级检测到事后回滚全覆盖。

## 设计原则（主人要求）

1. **自愈优先，不要骚扰** — 纠偏系统检测到问题时，应自动判断和修复，而不是弹窗/通知骚扰主人。只有真正需要人工决策的不可逆操作才通知。notify-send桌面弹窗已彻底禁用，未来也不应恢复。
2. **假报警比真报警更危险** — 误报会消耗主人信任，导致真报警也被忽视。计数/阈值逻辑必须严格验证，宁可不报也不误报。

## 四层防御

### 第一层：执行纪律规则（CLAUDE.md）
- 改动范围声明：每次修改文件前必须声明范围
- 工具调用预算：默认300次（匹配max_turns=200），超70%警告，超100%必须暂停
- 注意：Hermes有两层预算——**IterationBudget**（run_agent.py，硬限制，max_turns=200控制）和**course-correct**（插件内，软限制，DEFAULT_BUDGET=300控制）。两者独立，course-correct只做通知不阻止。
- 禁止连锁修改：修改A→B出问题→修B→C出问题→必须暂停
- 不可逆操作必须确认

### 第二层：工具调用拦截Plugin（秒级）
- **文件**: `plugins/course-correct/` (course_correct.py + __init__.py + plugin.yaml)
- **pre_tool_call hook**: 不可逆操作检测（17种模式，Zora式评分0-100）+ 预算检查 + 文件修改次数检查 + **鲁班路由拦截**
  - 评分>=70 → **阻止**（返回action=block）
  - 评分<70 → 通知
- **鲁班路由拦截**（LUBAN_GUARD）：
  - 拦截 `write_file`/`patch`/`terminal` 对代码文件的创建/修改操作
  - 阻止的扩展名：`.py .js .ts .tsx .jsx .sh .bash .zsh .go .rs .java .kt .c .cpp .h .hpp .rb .php .swift .dart .lua .r .R .sql .pl .pm .m .mm .scala .clj`
  - 例外（不拦截）：`.yaml .yml .json .toml .ini .env .cfg .md .txt .csv .tsv .log .service .conf`
  - 例外路径：`/etc/ /proc/ /sys/` — **已修复（2026-05-12）**：`/tmp/ /var/tmp/`已从豁免列表移除（临时目录中的代码文件依然需要走鲁班流程）
  - terminal拦截条件：显式重定向到代码文件（`> file.py` / `tee file.py` / `cat > file.py`）
  - 被阻止时返回 `{"action": "block", "message": "请使用 execute_code 工具调用 luban.write_code()"}`
- **⚠️ 2026-05-12修复**：拦截消息从`MCP工具luban_write_code`降级为`execute_code工具调用luban.write_code()`，因为MCP Server不稳定（端口18792可连接但tools/list返回0工具），直接import luban_core更可靠
- **post_tool_call hook**: 记录每次工具调用到JSONL（带HMAC签名防篡改）
- **on_session_start**: 从全局计数文件恢复计数（跨session持久化）
- **on_session_end**: 清理+汇总
- **/course-correct** 命令: status/budget/goal/notify-test/files/reset

### 第三层：外部心跳监督Cronjob（5分钟级）
- **文件**: `~/.hermes/scripts/course_correct_monitor.py`
- 每5分钟读取JSONL指标
- 规则前置过滤 + MiniMax LLM语义判断
- LLM失败时规则fallback
- 输出注入到cronjob prompt

### 第四层：Git快照回滚
- **文件**: `~/.hermes/scripts/git_snapshot.sh`
- 对项目目录做git snapshot
- 保留最近10个快照

## 关键设计决策

1. 不可逆评分>=70 → 阻止；<70 → 通知
2. 预算70% → warning；100% → critical
3. 同一文件修改>=5次 → warning
4. 跨session持久化（global_counts.json，原子写入）
5. HMAC签名链防JSONL篡改
6. chattr +a额外保护（非ext4时静默失败）
7. LLM失败时规则fallback

## 迭代预算机制（重要）

Hermes有两套独立的预算系统：

**1. IterationBudget**（run_agent.py，硬限制）
- `max_turns: 90→200`（config.yaml）
- 每轮LLM调用（无论多少个tool call）消耗1次迭代
- `execute_code`等只读工具会被refund，不消耗迭代
- **_PRODUCTIVE_TOOLS**（run_agent.py第316行）：只读/信息类工具集，调用后自动refund
  - 包含：execute_code, search_files, read_file, web_search, session_search, skill_view, memory, todo 等
  - 效果：200次迭代上限 ≈ 200次"写操作"；搜索/探索类调用免费
- 子agent有独立预算：`delegation.max_iterations: 50→120`

**2. course-correct软限制**（插件内，只通知不阻止）
- `DEFAULT_BUDGET: 30→300`（匹配新上限）
- 超过阈值只发警告，不阻止操作

## 不可逆操作评分表

| 模式 | 评分 | 描述 |
|------|------|------|
| rm -rf | 95 | 递归强制删除 |
| rm -r | 85 | 递归删除 |
| rm -f | 80 | 强制删除 |
| git push --force | 90 | 强制推送 |
| drop table | 95 | 删除数据库表 |
| truncate table | 85 | 清空数据库表 |
| format /fs | 100 | 格式化磁盘 |
| taskkill /F | 70 | 强制杀进程 |
| reg delete | 85 | 删除注册表 |
| shutdown/reboot | 80 | 关机/重启 |
| systemctl stop/disable | 60 | 停止/禁用服务 |
| apt remove/purge | 70 | 卸载软件包 |
| pip uninstall | 50 | 卸载Python包 |

## 通知机制

1. notify-send桌面通知（Linux）
2. notifications.jsonl日志
3. pending_notifications目录（外部脚本可读取发送Telegram）

## 文件结构

```
plugins/course-correct/
├── course_correct.py    # 核心逻辑
├── __init__.py          # Hook注册
└── plugin.yaml          # Plugin manifest

~/.hermes/scripts/
├── course_correct_monitor.py  # Cronjob监督脚本
└── git_snapshot.sh            # Git快照脚本

~/.hermes/course-correct/
├── metrics/                   # JSONL指标文件
├── global_counts.json         # 跨session计数
├── .hmac_key                  # HMAC签名密钥
├── notifications.jsonl        # 通知日志
└── pending_notifications/     # 待发送通知
```

## 配置

- config.yaml: `plugins.enabled: [course-correct]`
- cronjob: 每5分钟执行course_correct_monitor.py
- CLAUDE.md: 执行纪律规则（规则6）

## 已知限制

1. 不可逆操作模式是静态列表，无法覆盖所有场景
2. 通知依赖桌面环境（无桌面时notify-send无效）— **已彻底禁用notify-send弹窗**
3. Git快照需要目标目录是git仓库或允许初始化
4. LLM语义判断有延迟（5分钟级），秒级检测由plugin覆盖
5. 预算耗尽不阻止（只通知），因为预算耗尽≠不可逆
6. **鲁班路由拦截已知绕过路径**（DeepSeek三轮审查确认，2026-05-09）：
   - `execute_code`不在`_LUBAN_GUARDED_TOOLS`中，模型可通过Python `open()`写代码文件绕过
   - `terminal`中的`python -c "open('x.py','w')..."`不会被正则匹配拦截
   - 间接执行（pip install恶意包、subprocess嵌套）无法拦截
   - 这些是应用层拦截的固有天花板，要彻底解决需操作系统级隔离（文件权限/容器）

## ⚠️ 关键踩坑：plugin import缺失导致拦截完全失效（2026-05-09修复）

**根因**：`plugins/course-correct/__init__.py`头部缺少`import os`和`import re`。
- `_is_code_file_operation()`第95行用了`os.path.splitext()`，第88行用了`re.search()`
- 每次调用都抛`NameError: name 'os' is not defined` / `name 're' is not defined`
- `invoke_hook()`用try/except包裹所有回调，异常被**静默吞掉**，返回空列表
- `get_pre_tool_call_block_message()`遍历空列表，返回None = 不拦截
- **后果**：29次代码文件违规操作全部畅通无阻，0次拦截记录

**修复**：在`__init__.py`头部添加`import os`和`import re`（在`import json`和`import logging`之后）

## ⚠️ 关键踩坑：跨session计数累积导致10978次假超预算（2026-05-11修复）

> 详细分析和通用防御模式见 `references/cross-session-count-accumulation.md`

**根因**：`_load_counts()`从`global_counts.json`恢复计数时，没有验证恢复的计数是否合理。
- 旧格式全局`call_count`字段跨session累积
- 同名session_id（如cronjob前缀相同）会继承历史脏数据
- 导致新session一启动就"超预算"（10978次/300上限），每次工具调用都弹窗

**修复**：三层安全检查：
1. JSONL文件不存在 → 不恢复（全新session）
2. JSONL文件超过1小时未写入 → 不恢复（旧session）
3. 恢复的计数 > JSONL行数+10 → 不恢复（异常计数，如10978 > 38行）

**同时修复**：
- 通知冷却从内存字典改为文件级持久化（`.notify_cooldown_*`文件），防止进程重启后冷却失效
- 冷却时间从60秒延长到5分钟
- metrics文件自动清理（超过3天的JSONL文件在`_ensure_dirs()`时自动删除）
- notify-send弹窗彻底禁用（只写日志+文件，不弹窗）

**⚠️ 关键踩坑：Plugin discovery进程隔离导致守卫在agent子进程中完全失效（2026-05-11发现）

- Gateway进程(PID 1394830)启动时调用`discover_plugins()`（gateway/run.py 第2489行），hooks注册成功
- Agent子进程（如CLI会话）启动时**没有调用`discover_plugins()`**，hooks为空
- `get_pre_tool_call_block_message()`遍历空hooks列表，返回None = 不拦截
- `invoke_hook()`的异常被静默吞掉（第9280行 `except Exception: pass`）

**验证方法**：
```python
from hermes_cli.plugins import get_plugin_manager
mgr = get_plugin_manager()
print('hooks:', {k: len(v) for k, v in mgr._hooks.items()})
# Agent子进程输出: {}（空）
**⚠️ 关键踩坑：Plugin discovery进程隔离导致守卫在agent子进程中完全失效（2026-05-11发现，2026-05-12修复）**

**根因**：`get_plugin_manager()`是进程内单例，但Gateway进程和Agent子进程是**不同进程**，各有一份独立的PluginManager实例。

- Gateway进程(PID 1394830)启动时调用`discover_plugins()`（gateway/run.py 第2489行），hooks注册成功
- Agent子进程（如CLI会话）启动时**没有调用`discover_plugins()`**，hooks为空
- `get_pre_tool_call_block_message()`遍历空hooks列表，返回None = 不拦截
- `invoke_hook()`的异常被静默吞掉（第9280行 `except Exception: pass`）

**⚠️ 修复1（2026-05-11）**：`plugins.py`模块级`invoke_hook()`函数加了`if not manager._hooks: manager.discover_and_load()`自动discovery，3行代码。新进程首次invoke_hook自动discovery后4工具拦截.py全部通过✅。

**⚠️ 修复2（2026-05-12）**：守卫拦截消息从`MCP工具luban_write_code`降级为`execute_code工具调用luban.write_code()`——因为MCP Server不稳定，直接import更可靠。

**修复后验证**：
```python
from hermes_cli.plugins import get_plugin_manager
mgr = get_plugin_manager()
print('hooks:', {k: len(v) for k, v in mgr._hooks.items()})
# 如果输出 {} → 守卫完全无效
# 如果输出 {'pre_tool_call': 1, ...} → 守卫已注册
```

**⚠️ 关键教训**：改完守卫代码后，**必须**用以上命令在当前进程验证hooks是否注册。不只是测试callback逻辑正确——进程级discovery问题可能导致改的代码永远不生效。

## DeepSeek审查历史

- 第一轮：8个🔴漏洞（无阻断、预算重启绕过、JSONL可篡改、通知不足等）
- 第二轮：4个🔴（跨session持久化、chattr无效、阈值过低、权限隔离）+ 3个🟡
- 修复后：跨session持久化、阻止阈值降到70、HMAC签名、原子写入、消息清洗
