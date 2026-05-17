# Disk Scan 设计文档 — CLI会话覆盖盲区修复

## 问题

Memory Steward 仅通过 Gateway API (port 9119) 发现会话，但 CLI 创建的会话不在 API 响应中。
截至 2026-05-08 22:15：419 个用户会话文件存在于磁盘但未被 steward 跟踪，今日 87 个会话（9,754 条消息）中的用户决策/偏好/事实完全遗漏。

## CLI 会话文件格式

位置：`~/.hermes/sessions/session_{session_id}.json`

```json
{
  "session_id": "20260508_214249_1169a8",
  "model": "astron-code-latest",
  "base_url": "xfyun",
  "platform": "cli",
  "session_start": "2026-05-08T21:42:49.1169a8",
  "last_updated": "2026-05-08T21:46:06.322645",
  "system_prompt": "...",
  "tools": [...],
  "message_count": 169,
  "messages": [
    {"role": "user", "content": "..."},
    {"role": "assistant", "content": "..."},
    {"role": "tool", "content": "{\"success\": true, ...}"},
    ...
  ]
}
```

**与 API 会话对象的关键差异**：
- 无 `is_active` 字段 — 需用 `last_updated` 判断是否仍在活跃（如 <5分钟则可能仍在进行）
- 无 `title` 字段 — 需从首条 user 消息推断，或留空
- 无 `started_at` Unix 时间戳 — 用 `session_start` ISO 字符串替代
- 无 `tool_call_count` — 需从 messages 中统计 `role == "tool"` 的消息数
- `messages` 直接内嵌在文件中（API 需分页获取）

## disk_scan 实现设计

### 新增命令

```bash
python3 memory_steward.py disk_scan [limit]
```

### 流程

```python
def disk_scan(limit=50):
    """磁盘扫描：发现API未覆盖的CLI会话，提取记忆"""
    conn = sqlite3.connect(str(DB_PATH))
    known = set(row[0] for row in conn.execute("SELECT session_id FROM session_state"))
    conn.close()

    sessions_dir = Path("~/.hermes/sessions").expanduser()
    files = sorted(sessions_dir.glob("session_*.json"), key=os.path.getmtime, reverse=True)

    new_sessions = []
    for f in files:
        sid = f.stem.replace("session_", "")
        if sid in known:
            continue
        if sid.startswith("cron_"):
            continue
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except:
            continue
        msgs = data.get("messages", [])
        # 跳过cron会话（首条消息含"cron job"）
        if msgs and "cron job" in str(msgs[0].get("content", ""))[:200]:
            continue
        # 跳过短对话
        if len(msgs) < SHORT_SESSION_THRESHOLD:
            _mark_session(sid, "BATCH_DIGESTED", _disk_to_api_format(data), len(msgs))
            continue
        # 跳过可能仍在活跃的会话（5分钟内更新过）
        last_updated = data.get("last_updated", "")
        if last_updated:
            from datetime import datetime, timezone
            try:
                lu = datetime.fromisoformat(last_updated).replace(tzinfo=timezone.utc).timestamp()
                if time.time() - lu < 300:  # 5分钟内仍在活跃
                    continue
            except:
                pass
        new_sessions.append((sid, data, len(msgs)))

    # 按消息数倒序处理（优先处理大型会话）
    new_sessions.sort(key=lambda x: x[2], reverse=True)
    to_process = new_sessions[:limit]

    total = 0
    for sid, data, msg_count in to_process:
        messages = data.get("messages", [])
        # 转换为API格式（estimate_message_timestamps需要）
        sess_meta = _disk_to_api_format(data)
        messages = estimate_message_timestamps(
            messages,
            sess_meta.get("started_at"),
            sess_meta.get("last_active"),
        )
        count = _extract_and_save(sid, messages, sess_meta)
        _mark_session(sid, "BATCH_DIGESTED", sess_meta, msg_count)
        total += count

    log.info("磁盘扫描完成: 发现%d个新会话, 处理%d个, 提取%d条记忆",
             len(new_sessions), len(to_process), total)

def _disk_to_api_format(data):
    """将磁盘会话文件格式转换为API会话对象格式"""
    from datetime import datetime, timezone
    started = None
    if data.get("session_start"):
        try:
            started = datetime.fromisoformat(data["session_start"]).replace(tzinfo=timezone.utc).timestamp()
        except:
            pass
    last_active = None
    if data.get("last_updated"):
        try:
            last_active = datetime.fromisoformat(data["last_updated"]).replace(tzinfo=timezone.utc).timestamp()
        except:
            pass
    msgs = data.get("messages", [])
    return {
        "id": data.get("session_id", ""),
        "source": "cli",
        "model": data.get("model", ""),
        "title": None,  # CLI会话无title
        "message_count": len(msgs),
        "tool_call_count": sum(1 for m in msgs if m.get("role") == "tool"),
        "is_active": False,  # 已结束的会话才被处理
        "started_at": started,
        "last_active": last_active,
    }
```

### 集成到 realtime_scan

在 `realtime_scan()` 末尾增加磁盘扫描步骤：

```python
# 阶段3（可选）：磁盘扫描补充API盲区
# 每小时执行一次（而非每5分钟），因为磁盘扫描较慢
if datetime.now().minute < 10:  # 仅在每小时的0-10分执行
    disk_scan(limit=20)
```

### Cronjob

```cron
30 * * * *  cd ~/.hermes/memory-steward && python3 memory_steward.py disk_scan 50
```

每小时30分运行，每次处理50个未跟踪会话。

## 注意事项

- **并发安全**：磁盘扫描和API扫描可能同时运行（不同cron），`_mark_session()` 需幂等
- **消息格式差异**：CLI文件的tool消息content是JSON字符串，API的tool消息格式可能不同
- **去重**：disk_scan处理后的会话如果API后来也发现，需避免重复处理（DB中已有记录则跳过）
- **性能**：1013+个文件的全量扫描约需5-10秒，可接受
