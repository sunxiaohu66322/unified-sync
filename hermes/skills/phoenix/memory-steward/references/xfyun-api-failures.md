# xfyun API 故障参考手册

## 典型故障：maas-coding-api 全局500

### 故障类型1：Token耗尽（错误码11210）

**本次故障现象（2026-05-12 01:18）**：
```
{"error":{"message":"xunfei response error: sid: ... msg: NotEnoughCvError:`mc7233de``astron-code-latest`tokens.total;business.total`125`\u0026`|`astron-code-latest,tokens.total`P`...","code":"11210"}}
```

**根因**：`astron-code-latest` 模型 `tokens.total` 额度为 0（PREPAID余额-1），即模型完全耗尽。

**识别特征**：
- HTTP 200，但 JSON 返回 `code: "11210"` 和 `NotEnoughCvError`
- `tokens.total: 0` 或 `tokens.total: PREPAID -1`
- 与普通500错误不同，此错误不会在重试后恢复，只能换模型

**修复方案**：
```bash
# 1. 临时测试API可用性
curl -s --max-time 15 https://maas-coding-api.cn-huabei-1.xf-yun.com/v2/chat/completions \
  -H "Authorization: Bearer $XFYUN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"astron-code-latest","messages":[{"role":"user","content":"say hi in 3 words"}],"max_tokens":20}'

# 2. 修改 memory_steward.py 的 DS_MODEL 环境变量，换用其他可用模型
#    查找 memory_steward.py 中的 DS_MODEL 配置
grep -n "DS_MODEL\|astron-code" ~/.hermes/memory-steward/memory_steward.py
```

### 故障类型2：500 Internal Server Error

**本次故障现象（2026-05-12 00:41）**：

```
500 Server Error: Internal Server Error for url: 
https://maas-coding-api.cn-huabei-1.xf-yun.com/v2/chat/completions
```

**影响范围**：本次 realtime + cold_start 阶段，所有 LLM 提取调用全部失败（5+ 次）。

**级联后果**：
1. DB memories 表无新增（写入在 LLM 调用之后）
2. facts.json 可能已部分写入（safe_json_writer 在 LLM 成功后写入 L1，LLM 失败时通常不会触发写入）
3. 漂移从 -3 扩大至 +9（20260512_003056 的 1 条记忆写入了 facts.json 但未入 DB）
4. 43 个漏提取会话未被补救（cold_start 阶段 LLM 不可用）

### 故障时的症状识别

| 症状 | 说明 |
|------|------|
| 大量 `ERROR LLM调用失败: 500 Server Error` | 某批次内所有会话提取均失败 |
| 漂移持续扩大 | facts.json 有记录但 DB 无对应 memories |
| cold_start 提取数为0 | 所有历史会话 LLM 提取均失败 |

### 故障时的处理流程

```
xfyun 500 全局故障检测：
  ↓
如果 realtime 阶段 >3 个 500 错误
  ↓
立即中止阶段2（避免浪费 API quota）
  ↓
记录本次漂移扩大（+N）
  ↓
在报告中标记 🔴 API不可用
  ↓
API 恢复后：
  1. 运行 detect-missed-extractions.sh --reset
  2. 运行 cold_start N（补救积压）
  3. 验证漂移归零
```

### 故障期间的 safe_json_writer 行为

当 LLM 提取成功后，`memory_steward.py` 会：
1. 将记忆写入 DB memories 表（事务内）
2. 调用 `phoenix.safe_json_writer` 写入 facts.json

当 LLM 失败时，**通常不会触发写入**（因为 facts.json 写入在 LLM 成功之后）。但如果 LLM 在事务提交前失败，可能出现：
- facts.json 已写入（safe_json_writer 在 DB 提交前被调用）
- DB memories 表无对应记录
- → 漂移 +1

### API 恢复后的验证命令

```bash
# 验证漂移是否归零
python3 /tmp/ms_drift_check.py

# 验证漏提取是否已补救
cd ~/.hermes/memory-steward && bash scripts/detect-missed-extractions.sh 2>&1 | grep "truly_missed"

# 验证 API 可用
curl -s -o /dev/null -w "%{http_code}" \
  -X POST https://maas-coding-api.cn-huabei-1.xf-yun.com/v2/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model":"dummy","messages":[{"role":"user","content":"test"}]}'
```

### 已知 xfyun API 端点

| 端点 | 用途 | 已知故障模式 |
|------|------|-------------|
| `maas-coding-api.cn-huabei-1.xf-yun.com/v2/chat/completions` | LLM 记忆提取 | 500 Internal Server Error（服务端故障）；Token耗尽错误码11210（astron-code-latest额度耗尽，需换模型） |
| `maas-api.cn-huabei-1.xf-yun.com/v2/chat/completions` | 主聊天 API | 待补充 |

### 降级策略（xfyun 完全不可用时）

如果 xfyun API 持续不可用，可考虑使用备用 LLM Provider：

```python
# 在 memory_steward.py 中切换 Provider
# 参考 phoenix/config.json 的 provider 配置
```

> ⚠️ 此项待实现（2026-05-12 时 memory_steward.py 硬编码 xfyun Provider）
