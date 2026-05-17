# Phoenix V5.1 安装说明书

版本：V5.1 正式学员版
定位：Hermes Agent 的 Phoenix 五档路由 / 自愈 / Auto-Fusion 插件融合包
适用：macOS / Linux / Windows PowerShell

---

## 0. 先看结论

Phoenix V5.1 的安装不是“复制几个文件”。完整安装必须完成下面 7 件事：

1. 解压 `phoenix-v5.1-release.zip`
2. 运行安装器：macOS/Linux 用 `bash install.sh`，Windows 用 `install.ps1`
3. 交互式填写模型槽位、Provider、Base URL、API Key
4. 安装器复制 Phoenix 文件到 Hermes Home
5. 安装器同步 Phoenix 插件到 Hermes Agent bundled plugins 目录
6. 安装器运行 Doctor 自检/自愈
7. 安装器重启 Gateway，并复测 Doctor / Auto-Fusion / Gateway 状态

只有这 7 步都完成，才叫“安装融合完成”。

---

## 1. Phoenix V5.1 是什么

Phoenix V5.1 是一套嵌入 Hermes Agent 的五档模型路由与自愈系统。

核心能力：

- 五档路由：日常 / 中等 / 深度 / 大神 / 真神
- 高成本确认：`/深度`、`/大神`、`/真神` 必须先弹确认框
- 真模型切换：确认后调用 Hermes 原生 `AIAgent.switch_model()`，同步切换 model / provider / base_url / api_key / client
- 任务后切回默认模型：高档任务执行完自动切回 daily/default 模型
- ProviderResolver 防串 Key：模型、Provider、Base URL、API Key 绑定，不混用
- Doctor 自愈：检查安装、配置、插件、registry、Gateway 链路
- Auto-Fusion：扫描 Hermes 原生能力，生成融合报告
- Gateway 融合：安装后自动 restart/start Gateway

---

## 2. 重要口径：这版模型切换到底是不是嵌进 CLI / TUI / Gateway 了？

结论：是，Phoenix V5.1 的高档模型切换已经通过插件嵌入 CLI / TUI / Gateway 链路。

但要说准确：

| 入口 | 是否接入 Phoenix | 接入方式 | 说明 |
|---|---:|---|---|
| CLI | 是 | monkey-patch `AIAgent.run_conversation` + `AIAgent.chat` | CLI 也能拦截 `/深度`、`/大神`、`/真神` |
| TUI | 是 | Gateway hook + run_conversation monkey-patch | TUI 消息最终进入同一 Agent 流程 |
| Telegram | 是 | Gateway `pre_gateway_dispatch` + run_conversation monkey-patch | 需要 Telegram Token 才能真实收发 |
| 飞书 | 是 | Gateway `pre_gateway_dispatch` + run_conversation monkey-patch | 需要飞书应用配置才可真实收发 |
| 微信/Weixin | 是 | Gateway `pre_gateway_dispatch` + run_conversation monkey-patch | 需要微信/Weixin 配置才可真实收发 |
| API Server/Webhooks | 是 | Gateway/API 链路进入 run_conversation | 需要对应服务配置 |

Phoenix 没有修改 Hermes 核心源码。它是通过插件和 monkey-patch 嵌进去的。这样方便分发给学员，不需要学员改 Hermes 源码。

### 2.1 真切换和假切换的区别

旧问题：只在 hook 里返回：

```python
{"model": "xxx"}
```

这是假切换。因为 Hermes 只改模型名，不会同步 Provider / Base URL / Key / Client。

V5.1 的做法：

```text
用户输入 /深度 ...
→ Phoenix 弹确认框
→ 用户回复 确认
→ Phoenix 调用 AIAgent.switch_model(model, provider, api_key, base_url, api_mode)
→ Hermes 重建 client
→ 执行任务
→ 任务完成后切回 daily/default 模型
```

这才是真切换。

### 2.2 高档模型不是偷偷自动烧钱

V5.1 的安全策略：

- 日常 / 中等：默认正常执行，不弹高成本确认框
- 深度 / 大神 / 真神：必须用户显式输入 `/深度`、`/大神`、`/真神`
- 没有用户确认，不允许静默切到昂贵模型
- `pre_api_request` 里的无声切模型已被阻断

也就是说：

```text
深度学习是什么？
```

不会因为有“深度”两个字就自动切高档模型。

必须这样才触发：

```text
/深度 帮我分析这个项目
/大神 设计一套系统架构
/真神 做一个完整战略方案
```

---

## 3. 安装前准备

### 3.1 必须已安装 Hermes Agent

先确认 Hermes 可用：

```bash
hermes --version
hermes status --all
```

如果没有 Hermes，先安装 Hermes Agent：

```bash
curl -fsSL https://raw.githubusercontent.com/NousResearch/hermes-agent/main/scripts/install.sh | bash
```

再做基础设置：

```bash
hermes setup
```

### 3.2 准备模型信息

安装器会问模型配置。你至少要准备：

- 日常默认模型 primary
- 日常兜底模型 fallback
- Provider 名称
- Base URL
- API Key

示例：

```text
primary model: xiaomi/mimo-v2.5
fallback model: xiaomi/mimo-v2.5
provider: xiaomi
base_url: https://inference-api.nousresearch.com/v1
api_key: 现场输入，不要发到聊天里
```

高档模型可以按自己的账号情况配置，例如：

```text
deep: anthropic/claude-sonnet-4.6
god: anthropic/claude-opus-4.7
super_god: anthropic/claude-opus-4.7 + openai/gpt-5.5
```

如果你不知道怎么填，先用安装器默认值，后面再改。

---

## 4. 最推荐安装方式：把压缩包交给 Hermes 主模型安装

很多学员不是自己敲命令，而是把 `phoenix-v5.1-release.zip` 直接丢给 Hermes 主模型、Kimi、Claude Code 或其他代码 Agent，让它代装。

这没问题。但必须给主模型明确提示词，否则它可能只解压复制文件，不会完成 Doctor / Gateway / Auto-Fusion 闭环。

请把下面这段完整复制给主模型。

### 4.1 主模型代装标准提示词

```text
你现在负责帮我安装 Phoenix V5.1。

请严格按下面要求执行，不要跳步，不要省略验收：

一、找到安装包
1. 找到我上传或指定的 phoenix-v5.1-release.zip。
2. 解压它。
3. 进入解压后的目录。

二、执行安装器
4. 如果当前系统是 macOS 或 Linux，执行：
   bash install.sh
5. 如果当前系统是 Windows，执行：
   powershell -ExecutionPolicy Bypass -File .\install.ps1

三、Key 安全要求
6. 安装过程中需要 API Key 时，必须让我在终端现场输入。
7. 不要让我把 API Key 发到聊天里。
8. 不要输出明文 API Key。
9. 不要把 API Key 写进安装报告。
10. 报告里只能写 env:KEY_NAME 或 [REDACTED]。

四、模型配置原则
11. primary 是日常默认模型，正常接活。
12. fallback 是兜底模型，primary 欠费、超时、不可用时才救场。
13. primary 和 fallback 可以一样，但不推荐，因为这样没有真正双保险。
14. 高档模型 deep/god/super_god 必须保留确认框，不能静默切换。
15. 每个模型必须绑定正确的 provider / base_url / api_key，不准串 Key。

五、禁止事项
16. 不要修改 Hermes 核心源码。
17. 不要改 run_agent.py、gateway/run.py、cli.py 等 Hermes 核心文件。
18. Phoenix 必须通过插件、config.yaml、.env、Doctor、自愈链路完成融合。
19. 不要删除我的 sessions、logs、memory、skills。
20. 不要执行危险清理命令。

六、安装后必须验收
21. 安装器完成后，继续执行：
   python3 ~/.hermes/phoenix/doctor.py --verify
   python3 ~/.hermes/phoenix/auto_fusion.py --report
   hermes gateway status
   hermes status --all

七、Gateway 处理
22. 如果 Gateway 不是 running，执行：
   hermes gateway restart
23. 如果 restart 失败，再执行：
   hermes gateway start
24. 然后再次执行：
   hermes gateway status

八、最终汇报格式
25. 最终请按下面格式汇报：
   - Phoenix 文件是否安装成功
   - 插件是否同步成功
   - Doctor 是否 SUMMARY PASS
   - Auto-Fusion 是否 100%
   - Gateway 是否 running
   - CLI/TUI/Gateway 链路是否已接入
   - Telegram/飞书/微信是否 configured
   - 如果某个平台没有 Token，请写“未配置，无法真实收发验证”，不要假装通过
   - 如果有失败项，写清楚失败原因和下一步修复命令
```

### 4.2 为什么要这么提示

因为 Phoenix V5.1 的完整安装标准不是“zip 解压成功”，而是：

```text
安装文件
→ 同步插件
→ 写配置
→ 写 Key 到本机 .env
→ Doctor 自愈
→ Gateway 重启
→ Doctor 复测
→ Auto-Fusion 报告
→ 平台状态检查
```

主模型只有按这个链路执行，才是真的帮你装好了。

---

## 5. 手动安装方式：macOS / Linux

### 5.1 解压

```bash
unzip phoenix-v5.1-release.zip -d phoenix-v5.1-release
cd phoenix-v5.1-release
```

### 5.2 执行安装器

```bash
bash install.sh
```

安装器会自动做：

- 检测系统
- 检测 Hermes Home
- 自动探测 Hermes Agent 源码目录
- 备份旧配置
- 复制 Phoenix 文件
- 安装皮肤
- 同步 Phoenix 插件到 Hermes bundled plugins
- 写入模型槽位配置
- 写入 Provider 配置
- 隐藏输入 API Key
- 运行 Doctor 修复
- 重启 Gateway
- 复跑 Doctor 验证

### 5.3 安装完成后手动复测

```bash
python3 ~/.hermes/phoenix/doctor.py --verify
python3 ~/.hermes/phoenix/auto_fusion.py --report
hermes gateway status
hermes status --all
```

预期：

```text
SUMMARY PASS
融合度: 100%
Gateway running
```

---

## 6. 手动安装方式：Windows PowerShell

进入解压目录后执行：

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

安装后复测：

```powershell
python $env:USERPROFILE\.hermes\phoenix\doctor.py --verify
python $env:USERPROFILE\.hermes\phoenix\auto_fusion.py --report
hermes gateway status
hermes status --all
```

说明：Windows 侧依赖 PowerShell / Python / Hermes 本身可用。若机器没有 `python` 命令，需要先安装 Python 或用 `py` 替代。

---

## 7. 平台配置：Telegram / 飞书 / 微信

Phoenix V5.1 可以接入 Gateway 平台，但平台真实收发需要你自己的 Token 或应用配置。

### 7.1 没有 Token 时能验证什么

可以验证“安装融合层”：

```bash
python3 ~/.hermes/phoenix/doctor.py --verify
python3 ~/.hermes/phoenix/auto_fusion.py --report
hermes gateway status
hermes status --all
```

这能证明：

- Phoenix 文件安装成功
- 插件同步成功
- 配置结构存在
- Doctor 自愈通过
- Auto-Fusion 闭环通过
- Gateway 服务可启动
- 平台入口具备配置能力

但不能证明 Telegram / 飞书 / 微信真实收发通过。

### 7.2 有 Token 后怎么配置

运行：

```bash
hermes gateway setup
```

按 Hermes 引导配置：

- Telegram Bot Token
- 飞书 App ID / App Secret / 事件订阅
- 微信/Weixin 相关配置

配置完重启：

```bash
hermes gateway restart
hermes status --all
```

### 7.3 真实平台验收文字

在真实 Telegram / 飞书 / 微信里发：

```text
你好
```

预期：正常回复。

再发：

```text
/深度 帮我分析这个项目
```

预期：先弹高成本确认框。

然后回复：

```text
确认
```

预期：Phoenix 自动切到 deep 模型执行，任务完成后切回默认模型。

取消测试：

```text
/大神 设计一套系统架构
```

弹框后回复：

```text
取消
```

预期：任务取消，不调用高档模型。

降级测试：

```text
/真神 做一个完整战略方案
```

弹框后回复：

```text
降级
```

预期：使用默认模型执行，不切高档模型。

---

## 8. 五档路由怎么用

| 档位 | 触发方式 | 是否自动切高档 | 是否确认 | 说明 |
|---|---|---:|---:|---|
| 日常 | 普通聊天 | 否 | 否 | 默认模型处理 |
| 中等 | 普通代码/文案/总结 | 否 | 否 | 当前版本不静默切昂贵模型 |
| 深度 | `/深度 ...` | 确认后切 | 是 | Sonnet 级深度分析 |
| 大神 | `/大神 ...` | 确认后切 | 是 | Opus 级架构/系统设计 |
| 真神 | `/真神 ...` | 确认后切 | 是 | 顶级复杂任务，按配置执行 |

注意：

- 不是看到“深度”两个字就触发
- 必须以 `/深度`、`/大神`、`/真神` 开头
- 高档确认前不调用高档模型
- 确认后自动切换
- 执行完自动切回默认模型

---

## 9. 安装后验收标准

### 9.1 必跑命令

```bash
python3 ~/.hermes/phoenix/doctor.py --verify
python3 ~/.hermes/phoenix/auto_fusion.py --report
hermes gateway status
hermes status --all
```

### 9.2 通过标准

```text
Doctor: SUMMARY PASS
Auto-Fusion: 融合度 100%
Gateway: running
```

### 9.3 平台状态怎么判断

`hermes status --all` 中：

- `configured` / `connected`：代表平台已配置，下一步做真实收发测试
- `not configured`：代表没有 Token，不算失败，只是还没配置平台
- Gateway `stopped`：需要 restart/start
- Gateway `running` 但平台 not configured：安装融合通过，平台待配置

---

## 10. 常见问题

### Q1：安装器跑完就算成功吗？

不够。必须看 Doctor、Auto-Fusion、Gateway。

```bash
python3 ~/.hermes/phoenix/doctor.py --verify
python3 ~/.hermes/phoenix/auto_fusion.py --report
hermes gateway status
```

### Q2：Telegram / 飞书 / 微信没 Token，可以说通过吗？

不能说真实收发通过。

只能说：

```text
安装融合链路通过，平台未配置 Token，真实收发待配置后验证。
```

### Q3：模型切换会不会串 Key？

V5.1 用 ProviderResolver 做模型绑定：

```text
model → provider → base_url → api_key_env/api_key
```

不靠当前 Provider 乱兜底。

### Q4：为什么不直接改 Hermes 核心源码？

因为 Phoenix 要分发给学员。改 Hermes 核心源码不现实，升级 Hermes 后也容易冲突。

V5.1 采用插件 + monkey-patch 方案，零侵入融合。

### Q5：高档模型会不会自动烧钱？

不会。

只有 `/深度`、`/大神`、`/真神` 并且用户回复“确认”后，才会切高档模型。

### Q6：出了问题先看哪里？

按顺序跑：

```bash
python3 ~/.hermes/phoenix/doctor.py --verify
python3 ~/.hermes/phoenix/doctor.py --fix
python3 ~/.hermes/phoenix/doctor.py --verify
python3 ~/.hermes/phoenix/auto_fusion.py --report
hermes gateway restart
hermes gateway status
```

---

## 11. 最终交付口径

正确说法：

```text
Phoenix V5.1 安装融合包已完成。安装器会自动安装 Phoenix、同步插件、写配置、运行 Doctor、自愈修复、重启 Gateway，并生成 Auto-Fusion 报告。CLI/TUI/Gateway 链路已通过 Phoenix 插件接入；Telegram/飞书/微信需要学员配置自己的 Token 后做真实收发验收。
```

不要这样说：

```text
所有平台 100% 已真实收发通过。
```

除非你真的在对应平台发过消息并收到回复。

---

## 12. 一句话

把 zip 丢给 Hermes 主模型时，不要只让它“安装”，要让它“安装 + Doctor + Auto-Fusion + Gateway restart + status --all + 平台状态汇报”。这才是 Phoenix V5.1 的完整融合安装。
