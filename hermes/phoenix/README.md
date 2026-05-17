# Phoenix V5.1 — 不死鸟智能架构

版本：V5.1 正式学员版
交付包：phoenix-v5.1-release.zip

---

## 0. 先看这里

如果你刚拿到这个压缩包，不要先翻代码。

先按这个顺序看文档：

| 顺序 | 文档 | 用途 |
|---:|---|---|
| 1 | `DELIVERY_GUIDE.md` | 交付总说明：这包是什么、链路怎么走、先看哪份文档 |
| 2 | `INSTALL_GUIDE.md` | 安装说明：怎么安装、怎么交给 Hermes 主模型代装、怎么验收 |
| 3 | `USER_GUIDE.md` | 使用说明：怎么聊天、怎么触发五档、怎么确认/降级/取消 |
| 4 | `ARCHITECTURE.md` | 架构说明：给技术学员/审计者看 |

一句话：

```text
先看 DELIVERY_GUIDE.md，再按 INSTALL_GUIDE.md 安装，装完按 USER_GUIDE.md 使用。
```

---

## 1. 这是什么

Phoenix V5.1 是基于 Hermes Agent 的增强架构，提供：

- 5档路由：日常 / 中等 / 深度 / 大神 / 真神
- 高成本确认框：`/深度`、`/大神`、`/真神` 必须确认后执行
- 真模型切换：确认后调用 Hermes 原生 `AIAgent.switch_model()`
- ProviderResolver：模型 / Provider / Base URL / API Key 绑定，防串 Key
- Doctor 自愈：安装后自动检查和修复
- Auto-Fusion：扫描 Hermes 原生能力并输出融合报告
- Gateway 自动重启：安装后自动 restart/start Gateway
- 多入口接入：CLI / TUI / Gateway / Telegram / 飞书 / 微信

---

## 2. 最推荐安装方式

如果你会用命令行，解压后执行：

```bash
bash install.sh
```

如果你想让 Hermes 主模型帮你装，请打开：

```text
INSTALL_GUIDE.md
```

复制里面“主模型代装标准提示词”给 Hermes 主模型。

不要只说“帮我安装一下”。

要让主模型完整执行：

```text
解压 → install.sh/install.ps1 → Doctor → Auto-Fusion → Gateway restart → status --all → 汇报平台配置状态
```

---

## 3. 安装后必跑验收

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

如果 Telegram / 飞书 / 微信显示 `not configured`，说明平台 Token 还没配置，不代表 Phoenix 安装失败。

真实平台收发必须配置 Token 后，在真实平台发消息测试。

---

## 4. 模型切换是否真实嵌入 CLI / TUI / Gateway

是。

准确说：Phoenix V5.1 通过插件和 monkey-patch 嵌入 Hermes Agent 流程，不修改 Hermes 核心源码。

链路：

```text
用户输入 /深度 ...
→ Phoenix 插件拦截
→ 弹确认框
→ 用户回复 确认
→ ProviderResolver 解析模型绑定
→ AIAgent.switch_model() 真切换
→ 执行任务
→ 执行完切回默认模型
```

覆盖：

- CLI
- TUI
- Gateway
- Telegram
- 飞书
- 微信/Weixin
- API Server / Webhooks

注意：Telegram / 飞书 / 微信需要平台 Token 才能真实收发。

---

## 5. 包含文件

| 路径 | 说明 |
|---|---|
| `DELIVERY_GUIDE.md` | 交付总说明 |
| `INSTALL_GUIDE.md` | 超详细安装说明 |
| `USER_GUIDE.md` | 使用说明 |
| `ARCHITECTURE.md` | 架构说明 |
| `install.sh` | macOS/Linux 安装器 |
| `install.ps1` | Windows PowerShell 安装器 |
| `doctor.py` | 安装后自检/自愈 |
| `auto_fusion.py` | Auto-Fusion 扫描报告 |
| `feature_registry.json` | 融合特性注册表 |
| `plugins/phoenix_full/` | Phoenix Hermes 插件 |
| `core/` | 核心配置 / ProviderResolver |
| `router/` | 五档路由引擎 |
| `executor/` | 执行管道 |
| `memory/` | 三层记忆框架，不含运行时数据 |
| `self_heal/` | 自愈系统 |
| `security/` | 安全和审批 |
| `integration/` | Gateway / Hook 集成 |

---

## 6. 安全说明

本发布包不应包含：

- `.env`
- API Key
- Token
- auth.json
- sessions/
- logs/
- data/
- cache/
- backups/
- __pycache__/
- *.pyc
- 开发者个人资料

学员自己的 API Key 由安装器交互式写入学员本机 `~/.hermes/.env`，不写入发布包。

---

## 7. 版本

Phoenix V5.1 — 浴火不灭，迭代永生。🔥
