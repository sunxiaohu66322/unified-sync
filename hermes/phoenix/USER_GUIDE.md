# Phoenix V5.1 使用说明书

版本：V5.1 正式学员版
对象：已经安装 Phoenix V5.1 的 Hermes Agent 用户

---

## 0. 先看结论

Phoenix V5.1 的核心使用方式很简单：

```text
普通聊天：直接说
深度分析：/深度 你的任务
大神架构：/大神 你的任务
真神方案：/真神 你的任务
```

高档任务会先弹确认框。你回复：

```text
确认
```

才会切高档模型执行。

你回复：

```text
降级
```

就用默认模型执行。

你回复：

```text
取消
```

就不执行。

---

## 1. Phoenix V5.1 的五档模型

| 档位 | 触发方式 | 是否确认 | 典型用途 |
|---|---|---:|---|
| 日常 | 普通说话 | 否 | 聊天、问答、翻译、轻任务 |
| 中等 | 普通代码/文案/总结 | 否 | 常规代码、文案、总结、自动化 |
| 深度 | `/深度 ...` | 是 | 深度分析、复杂排查、底层逻辑 |
| 大神 | `/大神 ...` | 是 | 架构设计、系统设计、技术方案 |
| 真神 | `/真神 ...` | 是 | 顶层设计、全盘战略、超复杂任务 |

注意：V5.1 采用安全路由口径。

- 普通消息不会自动烧高档模型
- 高档模型必须手动喊口令
- 必须确认后才切换
- 任务结束后自动切回默认模型

---

## 2. 模型角色：primary 和 fallback

安装时会看到两个容易混的词：

### 2.1 primary：日常默认模型

primary 是平时默认接活的模型。

例如：

```text
xiaomi/mimo-v2.5
```

### 2.2 fallback：兜底模型

fallback 是救场模型。

当 primary：

- 欠费
- 超时
- 限流
- 模型不可用
- Provider 端点异常

系统才考虑 fallback。

### 2.3 primary 和 fallback 可以一样吗

可以，但不推荐。

一样代表简单，但没有真正双保险。

推荐：

```text
primary: 你最常用、成本低、速度快的模型
fallback: 另一个稳定模型，最好不同 Provider 或本地模型
```

---

## 3. 真实模型切换是怎么发生的

Phoenix V5.1 不是只改模型名。

完整链路是：

```text
用户输入 /深度 ...
→ Phoenix 拦截消息
→ 展示确认框
→ 用户回复 确认
→ ProviderResolver 找到模型绑定
→ 调 Hermes 原生 AIAgent.switch_model()
→ 同步切换 model / provider / base_url / api_key / client
→ 执行任务
→ 执行完切回默认模型
```

这就是“真切换”。

### 3.1 覆盖哪些入口

| 入口 | Phoenix 是否接入 | 说明 |
|---|---:|---|
| CLI | 是 | 通过 run_conversation/chat monkey-patch 接入 |
| TUI | 是 | 通过 Gateway hook + run_conversation 接入 |
| Telegram | 是 | 通过 Gateway 接入，需要 Token 才能真实收发 |
| 飞书 | 是 | 通过 Gateway 接入，需要飞书应用配置 |
| 微信/Weixin | 是 | 通过 Gateway 接入，需要平台配置 |
| API Server/Webhooks | 是 | 经 Gateway/API 链路进入 Agent |

Phoenix 不改 Hermes 核心源码，靠插件嵌入。

---

## 4. 日常怎么用

### 4.1 普通任务

直接说：

```text
帮我总结这段话
```

```text
写一个 TypeScript 脚本，读取 CSV 并输出 JSON
```

```text
把这段英文翻译成中文
```

这些不会弹高成本确认框。

### 4.2 深度任务

```text
/深度 帮我分析这个报错的根因，并给出修复方案
```

系统会弹确认框。

你回复：

```text
确认
```

才执行。

### 4.3 大神任务

```text
/大神 帮我设计一套多 Agent 调度系统架构
```

适合系统设计、架构设计、技术选型。

### 4.4 真神任务

```text
/真神 帮我做一套完整 AI 产品商业化顶层方案
```

适合超复杂的全盘任务。成本高，必须确认。

---

## 5. 确认框怎么看

高档任务会出现类似：

```text
┌─────────────────────────────────────┐
│ 🟠 深度模式                          │
├─────────────────────────────────────┤
│ 任务: /深度 帮我分析这个项目...       │
│ 模型: anthropic/claude-sonnet-4.6    │
│ 预估Token: 约 xxxx                   │
│ 预估成本: 约 $x.xx                   │
├─────────────────────────────────────┤
│ ⚠️ 这是高成本任务，请确认：           │
│ • 回复「确认」→ 执行                  │
│ • 回复「降级」→ 用默认模型执行         │
│ • 回复「取消」→ 不执行                │
└─────────────────────────────────────┘
```

你有三个选择：

```text
确认
```

执行高档模型。

```text
降级
```

用默认模型执行。

```text
取消
```

不执行。

---

## 6. 平台使用

### 6.1 CLI

直接启动：

```bash
hermes
```

测试：

```text
你好
```

再测试：

```text
/深度 帮我分析 Phoenix 是否安装成功
```

预期：弹确认框。

### 6.2 TUI

如果你使用 Hermes TUI，直接发：

```text
/深度 帮我分析这个问题
```

预期也是弹确认框。

如果终端出现 CPR 相关提示，不一定是 Phoenix 坏，可能是终端交互兼容问题。可以换终端或用伪终端方式验证。

### 6.3 Telegram / 飞书 / 微信

先配置 Gateway 平台：

```bash
hermes gateway setup
hermes gateway restart
hermes status --all
```

然后在真实平台发：

```text
你好
```

再发：

```text
/深度 帮我分析这个项目
```

预期：

- 普通消息正常回复
- `/深度` 弹确认框
- 回复“确认”后执行

如果平台显示 `not configured`，说明 Token 还没配，不是 Phoenix 安装失败。

---

## 7. 安装后自检

任何时候怀疑系统没装好，先跑：

```bash
python3 ~/.hermes/phoenix/doctor.py --verify
python3 ~/.hermes/phoenix/auto_fusion.py --report
hermes gateway status
hermes status --all
```

通过标准：

```text
SUMMARY PASS
融合度: 100%
Gateway running
```

如果 Doctor 不通过，执行：

```bash
python3 ~/.hermes/phoenix/doctor.py --fix
python3 ~/.hermes/phoenix/doctor.py --verify
```

如果 Gateway 不 running：

```bash
hermes gateway restart
hermes gateway status
```

如果 restart 失败：

```bash
hermes gateway start
hermes gateway status
```

---

## 8. Auto-Fusion 报告怎么看

运行：

```bash
python3 ~/.hermes/phoenix/auto_fusion.py --report
```

重点看：

```text
融合度: 100%
待融合: 0
未知: 0
```

如果不是 100%，先跑：

```bash
python3 ~/.hermes/phoenix/doctor.py --fix
python3 ~/.hermes/phoenix/auto_fusion.py --report
```

---

## 9. 平台无 Token 时如何判断

没有 Telegram / 飞书 / 微信 Token 时，只能做安装融合验收，不能做真实收发验收。

可以确认：

- 文件装好了
- 插件同步了
- Doctor 过了
- Gateway 起来了
- Auto-Fusion 100%

不能确认：

- Telegram bot 真实收到了消息
- 飞书机器人真实回复了
- 微信真实收发了

正确汇报：

```text
安装融合链路已通过，平台未配置 Token，真实收发待配置后验证。
```

---

## 10. 学员把包交给主模型安装时怎么说

如果你把 zip 丢给 Hermes 主模型，让它代装，请复制：

```text
你现在负责帮我安装 Phoenix V5.1。

请严格执行：
1. 找到 phoenix-v5.1-release.zip。
2. 解压并进入目录。
3. macOS/Linux 执行 bash install.sh；Windows 执行 powershell -ExecutionPolicy Bypass -File .\install.ps1。
4. API Key 必须让我在终端现场输入，不准让我发到聊天里，不准输出明文。
5. 不要修改 Hermes 核心源码，只能通过 Phoenix 插件、配置、Doctor 完成融合。
6. 安装后必须执行：
   python3 ~/.hermes/phoenix/doctor.py --verify
   python3 ~/.hermes/phoenix/auto_fusion.py --report
   hermes gateway status
   hermes status --all
7. 如果 Gateway 没 running，执行 hermes gateway restart；失败再 hermes gateway start。
8. 最终汇报 Doctor 是否 PASS、Auto-Fusion 是否 100%、Gateway 是否 running、Telegram/飞书/微信是否 configured。没有 Token 就写未配置，不能假装真实收发通过。
```

---

## 11. 常见问题

### Q1：为什么“深度学习是什么”不会弹框？

因为 V5.1 只认 `/深度`、`/大神`、`/真神`。

这是为了避免误触发高成本模型。

### Q2：高档任务执行后会一直停在高档模型吗？

不会。

任务完成后会切回默认模型。

### Q3：如果高档模型切换失败，会怎样？

Phoenix 会取消昂贵任务，不会偷偷用错误端点继续请求。

### Q4：Key 会不会泄露？

安装器要求隐藏输入。日志和报告只允许显示：

```text
env:KEY_NAME
[REDACTED]
```

不要把 Key 发给聊天模型。

### Q5：怎么看平台有没有配置？

```bash
hermes status --all
```

看到 `not configured` 就是还没配 Token。

---

## 12. 一句话

Phoenix V5.1 的正确使用方式：普通任务直接说；高档任务先喊 `/深度`、`/大神`、`/真神`；看到确认框后再决定确认、降级或取消。模型切换是真切换，执行完会切回默认模型。
