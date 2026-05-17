# fetch_messages() 三级回退架构

## 调用链

```
fetch_messages(session_id)
  ├─ [1] HTTP API: GET {HERMES_API}/{session_id}/messages
  │      端口: 9119 (127.0.0.1)
  │      失败时 → 回退到 [2]
  │
  ├─ [2] SQLite: state.db messages表
  │      查询: WHERE session_id = ? (精确匹配)
  │      无消息时 → 回退到 [3]
  │
  └─ [3] JSON文件: SESSIONS_DIR/session_{session_id}.json
         读取 messages 数组
```

## 已知问题

### 1. session_id 格式一致性

state.db 中 session_id 是完整格式（如 `cron_e3a85f8c206e_20260517_025654`），steward.db 也存储完整ID。
`fetch_messages()` 使用精确匹配 `WHERE session_id = ?`，**不使用 LIKE**。

验证方法：
```bash
# 确认state.db中有消息
sqlite3 ~/.hermes/state.db "SELECT COUNT(*) FROM messages WHERE session_id='FULL_ID';"
```

### 2. 网关关闭时全部失败

当 Hermes 网关未运行（端口9119不可达）时：
- [1] HTTP API 失败 → 回退到 [2]
- [2] SQLite 通常可用，但可能因并发锁（state.db被其他进程占用）失败
- [3] JSON 文件可能不存在（WebUI存储格式变更后）

**结果**：所有会话都报"无法获取消息"，不仅是cron会话。

### 3. 日志中的截断ID

日志使用 `sid[:15]` 截断显示（如 `cron_e3a85f8c20`），但实际查询使用完整ID。
不要被日志截断误导——实际查询是精确匹配完整ID。

## 诊断步骤

当"无法获取消息"大量出现时：

1. **检查网关状态**：`curl -s http://127.0.0.1:9119/` → 200=正常
2. **检查SQLite可达性**：`sqlite3 ~/.hermes/state.db "SELECT COUNT(*) FROM messages LIMIT 1;"`
3. **检查特定会话**：用完整session_id查state.db
4. **检查JSON回退**：`ls ~/.hermes/sessions/session_{FULL_ID}.json`

## 与漏提取的关系

"无法获取消息"直接导致 `extracted_facts=0`。当三级回退全部失败时：
- 会话被标记为 BATCH_DIGESTED（因为代码 `continue` 跳过，不提取记忆）
- 下次扫描时该会话已在 processed 集合中，不再重试
- 累积形成"truly_missed"会话（BATCH_DIGESTED + 0 facts + 0 actual memories）

**补救**：`detect-missed-extractions.sh --reset` 将这些会话重置为UNPROCESSED，
下次 `batch_digest()` 会重新尝试获取消息。

## 代码位置

- `fetch_messages()`: memory_steward.py 第207行
- `_fetch_messages_from_db()`: 第227行
- `_fetch_messages_from_json()`: 第272行
- 阶段0扫描循环: 第882-906行
