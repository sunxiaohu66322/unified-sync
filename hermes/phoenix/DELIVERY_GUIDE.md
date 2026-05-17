# Phoenix V5.1 学员交付总说明

版本：Phoenix V5.1 正式学员版
交付包：phoenix-v5.1-release.zip
定位：给学员丢给 Hermes 主模型自动安装、自动融合、自动验收的完整交付包

---

## 0. 先说清楚：这次到底应该有几份文档？

应该有 3 份主文档 + 1 份技术文档。

### 你先看哪份？

| 文档 | 文件名 | 谁看 | 解决什么问题 |
|---|---|---|---|
| 交付总说明 | `DELIVERY_GUIDE.md` | 所有人先看 | 这包是什么、先看哪份、完整链路是什么 |
| 安装说明 | `INSTALL_GUIDE.md` | 安装的人 / Hermes 主模型 | 怎么安装、怎么把 zip 丢给主模型、怎么验收 |
| 使用说明 | `USER_GUIDE.md` | 学员日常使用 | 怎么聊天、怎么触发五档、怎么确认、怎么测试平台 |
| 架构说明 | `ARCHITECTURE.md` | 技术学员 / 审计者 | Phoenix V5.1 架构、路由、插件、自愈、融合原理 |

一句话：

```text
先看 DELIVERY_GUIDE.md。
安装时看 INSTALL_GUIDE.md。
装完使用看 USER_GUIDE.md。
想审代码和架构看 ARCHITECTURE.md。
```

---

## 1. 这套包交付的是什么

Phoenix V5.1 是 Hermes Agent 的五档路由融合包。

它不是单独的聊天软件，也不是替代 Hermes。

它做的是：

```text
把 Phoenix 的路由、自愈、记忆、模型切换、确认框、Auto-Fusion 能力融合进 Hermes。
```

完整融合后，学员可以继续使用自己的 Hermes：

- CLI
- TUI
- Gateway
- Telegram
- 飞书
- 微信/Weixin
- API Server / Webhooks

Phoenix 会在 Hermes 的 Agent 流程里接管五档路由和高成本确认。

---

## 2. 学员最常见安装场景

大部分学员不会自己一条条命令敲。

他们会这样：

```text
把 phoenix-v5.1-release.zip 丢给自己的 Hermes 主模型 / Kimi / Claude Code / 其他代码 Agent，让它帮忙安装。
```

所以这次交付包必须支持这个场景。

正确流程不是“让主模型解压一下”。

正确流程是：

```text
上传/指定 zip
→ 主模型解压
→ 主模型运行 install.sh 或 install.ps1
→ 安装器引导填写模型和 Key
→ 安装器复制 Phoenix 文件
→ 安装器同步 Phoenix 插件到 Hermes bundled plugins
→ 安装器写入配置
→ 安装器运行 Doctor --fix
→ 安装器重启 Gateway
→ 主模型继续跑 Doctor --verify
→ 主模型跑 Auto-Fusion --report
→ 主模型跑 hermes gateway status / hermes status --all
→ 主模型汇报哪些平台 configured，哪些平台未配置 Token
```

只有这条链路走完，才叫安装完成。

---

## 3. 直接给 Hermes 主模型的安装提示词

学员可以直接复制下面这段给自己的 Hermes 主模型。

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

---

## 4. 安装链路到底会怎么走

### 4.1 文件路径

安装后核心路径如下：

```text
~/.hermes/phoenix/
```

这是 Phoenix 主目录。

里面会有：

```text
INSTALL_GUIDE.md
USER_GUIDE.md
ARCHITECTURE.md
DELIVERY_GUIDE.md
doctor.py
auto_fusion.py
feature_registry.json
plugins/phoenix_full/
core/
router/
executor/
memory/
self_heal/
security/
integration/
```

Hermes 主配置仍在：

```text
~/.hermes/config.yaml
~/.hermes/.env
```

Phoenix 插件会同步到 Hermes Agent bundled plugins 目录。

安装器会自动探测 Hermes Agent 源码位置，优先级大概是：

```text
$HERMES_AGENT_DIR
~/.hermes/hermes-agent
~/hermes-agent
~/projects/hermes-agent
~/Desktop/hermes-agent
/mnt/projects/hermes-agent
```

找到后同步到：

```text
<hermes-agent>/plugins/phoenix_full/
```

如果没找到 Hermes Agent 源码目录，安装器不会瞎改核心源码，只会提示 bundled 插件同步受限，并通过 Doctor 报告。

### 4.2 安装器会做什么

macOS/Linux：

```bash
bash install.sh
```

Windows：

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

安装器动作：

1. 检测系统
2. 检测 Hermes Home
3. 自动探测 Hermes Agent 源码路径
4. 备份旧配置
5. 复制 Phoenix 文件到 `~/.hermes/phoenix/`
6. 安装 Phoenix 皮肤
7. 同步 Phoenix 插件到 Hermes bundled plugins
8. 交互式填写模型槽位
9. 隐藏输入 API Key
10. 写入 `~/.hermes/config.yaml`
11. 写入 `~/.hermes/.env`
12. 安装/修复 `feature_registry.json`
13. 运行 `doctor.py --fix`
14. 重启 Gateway
15. 运行 `doctor.py --verify`
16. 输出下一步验收命令

---

## 5. 自动化模型切换到底怎么走

### 5.1 总链路

```text
用户消息进入 Hermes
→ Phoenix 插件拦截
→ 判断是否是 /深度 /大神 /真神
→ 如果不是高档命令，正常走默认模型
→ 如果是高档命令，Phoenix 返回确认框，不调用高档模型
→ 用户回复 确认 / 降级 / 取消
→ 确认：ProviderResolver 解析模型绑定
→ 调 Hermes 原生 AIAgent.switch_model()
→ 执行任务
→ 执行完成后切回默认模型
```

### 5.2 CLI 路径

```text
hermes CLI
→ AIAgent.chat()
→ Phoenix patch 捕获用户消息
→ AIAgent.run_conversation()
→ Phoenix 统一拦截
→ 确认框 / switch_model / 执行 / 切回默认模型
```

### 5.3 TUI 路径

```text
Hermes TUI
→ TUI Gateway Server
→ pre_gateway_dispatch hook
→ AIAgent.run_conversation()
→ Phoenix 统一拦截
→ 确认框 / switch_model / 执行 / 切回默认模型
```

### 5.4 Telegram / 飞书 / 微信路径

```text
平台消息
→ Hermes Gateway 平台 Adapter
→ pre_gateway_dispatch hook
→ AIAgent.run_conversation()
→ Phoenix 统一拦截
→ 确认框 / switch_model / 执行 / 切回默认模型
→ Gateway 回发消息到平台
```

前提：平台 Token 已配置。

如果平台没有 Token，只能验证安装融合链路，不能验证真实收发。

### 5.5 为什么这是“真切换”

V5.1 不走假切换：

```python
{"model": "xxx"}
```

这种只改模型名，不改 client，容易把 Claude 模型名发到错误 Provider。

V5.1 走：

```python
AIAgent.switch_model(model, provider, api_key, base_url, api_mode)
```

所以会同步：

- model
- provider
- base_url
- api_key
- client

这才叫真切换。

---

## 6. 五档怎么用

| 档位 | 用法 | 是否确认 | 说明 |
|---|---|---:|---|
| 日常 | 直接发消息 | 否 | 默认模型处理 |
| 中等 | 直接发代码/文案/总结任务 | 否 | 当前不会无声切高档 |
| 深度 | `/深度 任务内容` | 是 | 深度分析 |
| 大神 | `/大神 任务内容` | 是 | 架构/系统设计 |
| 真神 | `/真神 任务内容` | 是 | 顶层方案/超复杂任务 |

高档命令示例：

```text
/深度 帮我分析这个报错的根因
```

```text
/大神 设计一个多 Agent 调度架构
```

```text
/真神 做一套 AI 产品商业化顶层方案
```

确认框出现后：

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

## 7. 装完怎么验收

### 7.1 安装融合验收

不需要 Telegram / 飞书 / 微信 Token。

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

这代表：

- Phoenix 文件装好了
- 插件同步了
- Doctor 过了
- Auto-Fusion 闭环了
- Gateway 能跑

### 7.2 真实平台收发验收

需要平台 Token。

先配置：

```bash
hermes gateway setup
hermes gateway restart
hermes status --all
```

然后在真实平台发：

```text
你好
```

预期：正常回复。

再发：

```text
/深度 帮我分析这个项目
```

预期：弹确认框。

回复：

```text
确认
```

预期：执行高档模型，执行完切回默认模型。

---

## 8. 最终交付包里有什么

应该包含：

```text
DELIVERY_GUIDE.md
INSTALL_GUIDE.md
USER_GUIDE.md
ARCHITECTURE.md
README.md
install.sh
install.ps1
doctor.py
auto_fusion.py
feature_registry.json
phoenix.yaml
tools_acceptance_test.py
plugins/phoenix_full/
core/
router/
executor/
memory/
self_heal/
security/
integration/
...
```

不应该包含：

```text
.env
auth.json
sessions/
logs/
data/
cache/
backups/
__pycache__/
*.pyc
任何开发者 API Key
任何开发者个人资料
```

---

## 9. 学员最终汇报应该长什么样

安装成功汇报模板：

```text
Phoenix V5.1 安装完成。

- Phoenix 文件：已安装到 ~/.hermes/phoenix
- Phoenix 插件：已同步到 Hermes bundled plugins
- Doctor：SUMMARY PASS
- Auto-Fusion：融合度 100%
- Gateway：running
- CLI/TUI/Gateway：已接入 Phoenix 路由链路
- Telegram：未配置 Token，无法真实收发验证
- 飞书：未配置 Token，无法真实收发验证
- 微信：未配置 Token，无法真实收发验证

下一步：如需平台真实收发，请运行 hermes gateway setup 配置 Token 后，在真实平台发送“你好”和“/深度 ...”测试。
```

平台已配置后的汇报模板：

```text
Phoenix V5.1 平台验收完成。

- Gateway：running
- Telegram：真实消息收发通过
- 飞书：真实消息收发通过
- 微信：真实消息收发通过
- 普通消息“你好”：正常回复
- 高档命令“/深度 ...”：已弹确认框
- 回复“确认”：已执行
- 任务后：已切回默认模型
```

没测过的平台不要写通过。

---

## 10. 一句话

Phoenix V5.1 的交付标准不是“zip 能解压”，而是“安装器自动融合 + Doctor 自愈 + Gateway 重启 + Auto-Fusion 100% + 文档教会主模型代装 + 学员知道怎么验收”。
