# 死胡同熔断器实现细节（2026-05-12）

## 背景

Hermes在代码任务中反复钻死胡同，主人（非程序员）被迫充当"方向舵"和"熔断器"。
三层防御系统解决此问题：research-first skill（防不搜先做）→ 死胡同熔断器（防反复修补）→ DeepSeek自动论证（防视角受限）。

## 死胡同检测核心函数

**位置**：`plugins/course-correct/__init__.py` → `_check_deadend_pattern()`

### 3种检测模式

| 模式 | 阈值 | 常量 | 检测逻辑 |
|------|------|------|----------|
| 同一文件反复修改 | 3次 | `DEADEND_SAME_FILE_THRESHOLD` | 从patch/write_file/execute_code的args中提取file_path，记录时间戳，30分钟窗口内计数 |
| 同一错误重复出现 | 2次 | `DEADEND_SAME_ERROR_THRESHOLD` | 从tool result中检测Error/Exception/Traceback关键词，取前100字符作为snippet，30分钟窗口内计数 |
| 连续修补操作 | 5次 | `DEADEND_PATCH_CHAIN_THRESHOLD` | patch工具=修补，terminal中sed/awk/python3 -c等=修补，30分钟窗口内计数 |

### 冷却机制

- `DEADEND_COOLDOWN_SEC = 300`（5分钟）
- 同一session内，两次熔断提示间隔至少5分钟
- 防止连续触发骚扰

### 状态管理

- `_deadend_state: Dict[str, Dict[str, Any]]` — per-session状态
- 每个session包含：file_mods、error_patterns、patch_chain、last_alert
- 时间窗口30分钟（自动清理旧记录）
- session结束时在`_on_session_end`中清理

## 触发后动作

1. **写alert文件**：`{state_dir}/deadend_alert_{sid}.json`
   - 包含：ts、reason、session_id、tool
   - 供pre_llm_call在下一轮LLM调用时读取

2. **通知主人**：通过`cc.notify_owner()`发送Telegram通知

3. **调用DeepSeek**：`_trigger_deepseek_deadend_review()`
   - 构造prompt：任务描述+熔断原因+最后使用的工具
   - 调用`ds_review_runner.py --mode brainstorm-attack --effort high`
   - 超时180秒
   - 结果写入alert JSON的`deepseek_alternatives`字段
   - 失败静默跳过

## pre_llm_call注入

- 检查alert文件是否存在且<5分钟
- 注入内容：
  1. 熔断原因（"⚠️ [死胡同熔断] ..."）
  2. 4条建议操作（退后评估/搜索替代/列不同路径/停止修补）
  3. DeepSeek替代方案（如有）
- 注入后删除alert文件（一次性）
- 即使没有代码关键词也会检查alert（修复了V5.15的逻辑缺陷）

## 与其他skill的关系

| Skill | 关系 |
|-------|------|
| research-first | 第1层防御——防止"不搜先做"，在代码任务前强制调研 |
| deepseek-adversary | 第3层防御——熔断时自动调用brainstorm-attack模式 |
| luban | 死胡同防御协议定义在luban SKILL.md中，本插件是实现 |

## 验证结果

- ✅ 语法检查通过
- ✅ 同文件3次修改正确触发
- ✅ 同错误2次正确触发
- ✅ 冷却期正确抑制重复提示
- ✅ 不同文件不误触发
- ✅ DeepSeek runner存在且支持brainstorm-attack模式

## 已知限制

1. execute_code中的文件路径提取依赖正则匹配（`open('path')`），可能漏检
2. DeepSeek调用可能超时（180s），超时后静默跳过
3. 死胡同检测是per-session的，跨session不累积
4. 修补操作检测依赖工具名+命令模式匹配，可能误判
