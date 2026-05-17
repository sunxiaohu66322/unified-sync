# Claude Code常驻模式实测（2026-05-11）

## 背景

用户提出：鲁班每次启动Claude Code要几秒，能不能常驻一个空闲进程，随时调用？

## 方案：`--input-format stream-json` + `--output-format stream-json`

Claude Code CLI支持stream-json双向协议，可保持进程存活、通过stdin持续发送消息。

### 正确的输入格式

从Agent SDK源码（`claude_agent_sdk/_internal/client.py:210`）逆向获得：

```json
{"type": "user", "session_id": "", "message": {"role": "user", "content": "prompt"}, "parent_tool_use_id": null}
```

**注意**：不是 `{"type": "user_message", "content": "..."}` —— 这个格式会导致进程无响应（0字节输出）。

续跑时需传入上一轮result返回的`session_id`。

### 输出格式

NDJSON，每行一个JSON对象，type字段：
- `system` — 系统初始化
- `assistant` — Claude回复（含message.content[].text）
- `result` — 本轮结果（含session_id, total_cost_usd等）
- `stream_event` — 流式delta（需`--verbose`）

## 实测数据

### 简单任务（"say hello"）

| 模式 | 延迟 |
|------|------|
| 普通-p（每次新进程） | 6-8s |
| stream-json常驻（1st msg） | 12s |
| stream-json常驻（2nd msg） | 19s |

### 代码任务（创建文件）

| 模式 | 延迟 |
|------|------|
| 普通-p（每次新进程） | 19s |
| stream-json常驻（1st msg） | 44s |
| stream-json常驻（2nd msg） | 17s |

## 结论

**常驻模式不可行，反而更慢。**

1. **瓶颈在API调用，不在进程启动**。Claude Code的-p模式进程启动本身只需1-2秒，真正耗时是等讯飞API返回。常驻进程省不了这个时间。

2. **stream-json模式有额外协议开销**。维护会话状态、NDJSON序列化/反序列化，比简单-p模式多了处理层。

3. **续跑(2nd message)比第一条快**（17s vs 44s），但跟普通-p的19s差不多——因为普通-p每次也是独立请求，没有历史上下文拖累。

4. **当前鲁班的subprocess.run + -p模式已是最优解**。加上重试逻辑（401/403/429最多重试2次）解决偶发API错误即可。

## 踩坑记录

1. `--output-format stream-json` 必须同时加 `--verbose`，否则报错：`Error: When using --print, --output-format=stream-json requires --verbose`
2. `--input-format stream-json` 的输入格式文档缺失（GitHub issue #24594），需从Agent SDK源码逆向
3. `{"type": "user_message", "content": "..."}` 格式会导致进程静默无响应（0字节输出，进程不退出）
4. 非阻塞读取stdout时，`readline()`会阻塞——需用`select`+`fcntl O_NONBLOCK`或后台线程

## 相关文件

- Agent SDK输入格式源码：`/home/simon/.local/lib/python3.12/site-packages/claude_agent_sdk/_internal/client.py:210`
- 测试脚本：`/tmp/test_cc_stream6.py`（完整双向通信测试）
