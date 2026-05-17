# Hermes state.db Schema Reference

## sessions 表

| 列名 | 类型 | 说明 |
|------|------|------|
| id | TEXT PK | 会话ID，格式如 `20260512_104522_a037860e` |
| source | TEXT NOT NULL | 来源：`telegram`, `cli`, `cron` |
| user_id | TEXT | 用户ID |
| model | TEXT | 使用的模型 |
| model_config | TEXT | JSON配置 |
| system_prompt | TEXT | 系统提示词 |
| parent_session_id | TEXT | 父会话ID（resume时） |
| started_at | REAL NOT NULL | 启动时间戳(unix) |
| ended_at | REAL | 结束时间戳(unix) |
| end_reason | TEXT | 结束原因 |
| message_count | INTEGER DEFAULT 0 | 消息数 |
| tool_call_count | INTEGER DEFAULT 0 | 工具调用数 |
| input_tokens | INTEGER DEFAULT 0 | 输入token数 |
| output_tokens | INTEGER DEFAULT 0 | 输出token数 |
| cache_read_tokens | INTEGER DEFAULT 0 | 缓存读取token |
| cache_write_tokens | INTEGER DEFAULT 0 | 缓存写入token |
| reasoning_tokens | INTEGER DEFAULT 0 | 推理token |
| billing_provider | TEXT | 计费提供商 |
| billing_base_url | TEXT | 计费API地址 |
| billing_mode | TEXT | 计费模式 |
| estimated_cost_usd | REAL | 预估费用 |
| actual_cost_usd | REAL | 实际费用 |
| cost_status | TEXT | 费用状态 |
| cost_source | TEXT | 费用来源 |
| pricing_version | TEXT | 定价版本 |
| title | TEXT | 会话标题（存档时写入） |
| api_call_count | INTEGER DEFAULT 0 | API调用次数 |

## messages 表

| 列名 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PK | 自增ID |
| session_id | TEXT NOT NULL | 关联sessions.id |
| role | TEXT NOT NULL | `user`, `assistant`, `tool`, `session_meta` |
| content | TEXT | 消息内容 |
| tool_call_id | TEXT | 工具调用ID |
| tool_calls | TEXT | 工具调用JSON |
| tool_name | TEXT | 工具名 |
| timestamp | REAL NOT NULL | 时间戳 |
| token_count | INTEGER | token数 |
| finish_reason | TEXT | 结束原因 |
| reasoning | TEXT | 推理内容 |
| reasoning_details | TEXT | 推理详情 |
| codex_reasoning_items | TEXT | Codex推理项 |
| reasoning_content | TEXT | 推理内容 |
| codex_message_items | TEXT | Codex消息项 |

## 常用查询

```sql
-- 查找未标题的telegram会话
SELECT id, started_at FROM sessions WHERE source = 'telegram' AND title IS NULL ORDER BY started_at DESC;

-- 查看某会话的对话内容
SELECT role, content FROM messages WHERE session_id = ? ORDER BY timestamp ASC;

-- 给会话命名
UPDATE sessions SET title = ?, ended_at = ? WHERE id = ? AND title IS NULL;

-- 验证所有会话已命名
SELECT COUNT(*) FROM sessions WHERE source = 'telegram' AND title IS NULL;
```

## 踩坑记录

- **没有 `updated_at` 列**：排序必须用 `started_at`，否则 `OperationalError: no such column: updated_at`
- **当前会话消息可能未写入DB**：刚开启的会话，messages表可能为空（消息还在内存中），此时无法从DB读取对话内容生成标题
- **cron会话也可能无标题**：存档时注意只处理目标source的会话，不要误操作cron会话
