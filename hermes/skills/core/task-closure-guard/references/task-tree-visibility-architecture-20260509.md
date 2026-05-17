# 任务树可见性架构教训（2026-05-10，v4.2+ASCII更新）

## 事件

主人投诉："一直说激活了激活了，其实都一直都是没有激活的"。

任务树系统7大机制代码都在跑，但主人完全看不到任何输出。

后续又发现：视觉框在Windows PowerShell SSH下完全不可见。

## 根因1：所有三轨都是"隐形"的

### Track 1: pre_llm_call注入 → LLM可以忽略
`[TaskTreeReport]`被注入到LLM context，但LLM可以在响应中完全不输出它。注入≠输出。

### Track 2: _write_visibility_status()看似每轮调用但实际不写文件
代码在`pre_llm_call`末尾确实有调用（第898行），但`_build_visual_report()`依赖`_ensure_session_lineage()`返回非None。对于旧会话resume场景，`_session_lineage_id`是None，链返回None，文件不写入。

**但**：cron session（由cronjob触发）会创建自己的lineage并写入文件，所以`.visibility_status.md`实际上是由cron session在维护，不是当前CLI会话。

### Track 3: Agent层追加 → 依赖Track 1且5轮才触发一次
run_agent.py行13917的追加逻辑只检查`_plugin_user_context`中是否有`[TaskTreeReport]`。而Track 1的Report只在`turn % 5 == 0`时注入，所以Track 3也只在第5、10、15...轮工作。

## 根因2：Unicode画线字符在Windows PowerShell SSH下不可见

主人通过Windows PowerShell SSH连接1号Linux。Track 3硬追加的视觉框使用Unicode画线字符（╭─╮│╰╯），在Windows PowerShell SSH下：
- 可能显示为方块（□）或问号（?）
- 即使显示，全角/半角混合时对齐也常出错
- Consolas/Lucida Console字体对这些字符渲染不稳定

主人原话："你那个弹窗我根本看不见"、"我大部分时间是用Windows PowerShell通过SSH在Windows端上看的"

## DeepSeek审查结论（2026-05-10）

审查了3个方案（纯ASCII框/Phoenix风格但ASCII/纯分隔线+缩进），结论：

1. **Unicode画线字符风险极高，不应依赖**——Windows PowerShell SSH兼容性差
2. **纯ASCII `+--|` 框 + emoji 是最佳折中**——主人要"类似Phoenix的线框格式"，`+--`替代`╭─`视觉相似且绝对兼容
3. **Track 3硬追加是必要的，不能只依赖LLM软输出**——但格式必须跨终端兼容
4. **Luban drift检测白名单**——plugins/目录开发迭代不算drift，需排除

最终选择：方案D（纯ASCII框 + emoji + [TaskTree]标识）

```
+-- 📋 TaskTree (turn #5) ------------------+
| ✅ 系统已激活                              |
| 📍 会话: 任务树可见性保障                  |
| 💡 使用todo工具创建任务以开始追踪           |
+--------------------------------------------+
```

## v4.2修复（2026-05-09 23:12部署）

### 1. Track 1：每轮注入（不再5轮间隔）
- `_REPORT_INTERVAL = 5` 已废弃，注释掉
- `[TaskTreeReport]` 改为每轮无条件注入
- `_ensure_session_lineage()` 会自动创建lineage（不依赖on_session_start）

### 2. Track 2：文件每轮更新
- `_write_visibility_status()` 在`pre_llm_call`末尾每轮调用
- 文件路径：`~/.hermes/task_trees/.visibility_status.md`
- 实测：cron session在持续更新此文件

### 3. Track 3：配合Track 1每轮触发
- run_agent.py行13917追加状态框
- 因为Track 1现在每轮注入`[TaskTreeReport]`，Track 3也每轮工作

### 4. Cronjob推送（已创建）
```
job_id: 45ee36eb2129
schedule: */5 * * * * (每5分钟)
action: 扫描~/.hermes/task_trees/ → 生成Phoenix风格报告 → send_message到telegram:main
```

## v4.2+ASCII修复（2026-05-10 01:35部署）

### 5. 视觉框格式：Unicode → 纯ASCII
- `_build_visual_report()` 和 `_write_visibility_status()` 的fallback格式
- 所有 ╭╮╰╯│─ 替换为 +--|
- emoji保留（Windows 10+ SSH支持UTF-8 emoji传递）

### 6. Luban drift检测白名单
- `hermes_integration.py` 行455加入白名单过滤
- `plugins/`、`runtime/`、`config/` 目录下的文件反复修改不算drift

## 验证命令

```bash
# 验证文件存在且更新（现在用纯ASCII格式）
cat ~/.hermes/task_trees/.visibility_status.md

# 验证gateway加载v4.2
grep 'task-tree-sync.*v4.2' ~/.hermes/logs/agent.log | tail -3

# 验证cronjob运行
hermes cron list
```

## 关键教训

1. **注入≠输出**：pre_llm_call注入到LLM context的内容，LLM可以忽略不输出。必须有独立于LLM的硬保障。
2. **on_session_start不可靠**：旧会话resume时此hook不触发。所有关键初始化必须有fallback路径（如`_ensure_session_lineage()`的自动创建）。
3. **间隔注入=大部分时间不可见**：5轮间隔意味着80%的轮次用户看不到任何输出。改为每轮注入。
4. **主人要的是"不用查就能看到"**：文件存在但需要手动cat不算"可见"。cronjob推送到Telegram才是真正的可见性保障。
5. **Unicode画线字符≠跨终端可见**：╭╮╰╯│─在Windows PowerShell SSH下可能乱码或不可见。任何需要跨终端的输出框必须用纯ASCII字符（+、-、|、=）。Emoji通常可以保留。
6. **drift检测≠开发迭代**：plugins/目录下的文件反复修改是正常开发，不是drift。白名单排除开发目录。
