# Hermes Sessions API Token获取

## 问题

Hermes Sessions API需要Bearer token认证，但：
- token不在环境变量中
- 不在配置文件明文存储
- 需要动态获取

## 解决方案

从dashboard HTML页面正则提取：
```python
import requests, re

resp = requests.get("http://127.0.0.1:9119/", timeout=10)
m = re.search(r'window\.__HERMES_SESSION_TOKEN__="([^"]+)"', resp.text)
token = m.group(1) if m else ""
```

## 限制

- dashboard服务（`hermes_cli.web_server.py`）必须在本地`127.0.0.1:9119`运行
- 如果dashboard服务未启动或端口不同，正则匹配失败，token为空字符串
- token为空时`fetch_sessions()`会收到401错误

## 状态检查

```bash
# 验证dashboard是否运行
curl -s http://127.0.0.1:9119/ | grep __HERMES_SESSION_TOKEN__
```

## 会话列表API

- 列表：`GET http://127.0.0.1:9119/api/sessions?limit=N&offset=N`
- 消息：`GET http://127.0.0.1:9119/api/sessions/{session_id}/messages?limit=N&offset=N`
- 每个消息包含：`timestamp`(Unix float), `role`(user/assistant/system), `content`, `id`等14字段

### 分页与排序

- API支持`limit`和`offset`参数进行分页
- 返回结构：`{"sessions": [...], "total": <int>}`，`total`为全部会话数
- **排序不稳定**：默认排序不严格按`last_active`倒序，旧会话可能出现在前50条之外
- 单次`limit=50`无法覆盖所有活跃会话（956+个会话时，只看前50个会遗漏）

### 会话对象关键字段

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | str\|null | 会话唯一ID（⚠️ 可能为None） |
| `title` | str\|null | 会话标题（⚠️ 可能为None，切片前必须 `or ''`） |
| `message_count` | int\|null | 消息总数（⚠️ 可能为None，用 `or 0`） |
| `tool_call_count` | int\|null | 工具调用次数 |
| `is_active` | bool | 是否仍在进行 |
| `started_at` | str | ISO时间戳 |
| `last_active` | float | Unix时间戳 |
| `source` | str | 来源(api_server/cli) |
| `model` | str | 使用的模型 |

### ⚠️ None值陷阱（2026-05-08实测）

API返回的会话对象中，`id`、`title`、`message_count`等字段可能为`None`（非缺失，而是key存在但值为null）。
`dict.get('title', '')` 在 `title=None` 时返回 `None`（不是空字符串），因为key存在。

**安全访问模式**：
```python
sid = s.get('id') or '?'           # None → '?'
title = (s.get('title') or '')[:60] # None → '' → 切片安全
msgs = s.get('message_count') or 0  # None → 0
```

### 全量分页扫描

API总共有1062+会话（2026-05-08实测），单次limit=50无法覆盖。全量扫描需循环翻页直到无新会话：
```python
all_sessions = []
offset = 0
while offset < 2000:
    resp = requests.get(f'{API}?limit=100&offset={offset}', headers=headers, timeout=10)
    data = resp.json()
    batch = data.get('sessions', [])
    if not batch: break
    all_sessions.extend(batch)
    offset += 100
```
