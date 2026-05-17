# 飞鸽客服自动回复方案研究 (2026-05-11)

## 背景

DyServer.exe 是3号Windows上的抖店客服自动回复软件，基于CefSharp内嵌浏览器。
主人想用轻量自写方案替代，核心需求极简：**客户发消息 → 自动回复"客服正在输入中"**。

## 关键发现：飞鸽客服没有公开的消息发送API

### 抖店开放平台API现状

| API分类 | 路径 | 能力 | 限制 |
|---------|------|------|------|
| 飞鸽API | op.jinritemai.com/docs/api-docs/188 | 客服相关操作 | 需要应用授权+企业认证 |
| 三方客服API | op.jinritemai.com/docs/api-docs/1532 | 第三方客服系统接入 | 需要服务商资质+审核 |
| 消息推送客服 | developer.open-douyin.com/.../message-push | 小程序客服消息 | **已不再开放新增接入** |

**核心结论**：飞鸽客服没有类似"发送消息给买家"的公开REST API。所有市面上的抖店客服自动回复工具（包括DyServer本身）都是**浏览器自动化方案**——模拟在飞鸽网页版输入框输入文字+点发送。

### 市面方案调研

1. **DyServer.exe** — CefSharp内嵌浏览器，.NET应用，370MB内存，Wine下不稳定
2. **"唯一客服"浏览器插件** (taoshihan) — Chrome扩展，模拟在飞鸽输入框输入+发送，支持关键词/AI回复
3. **Python + Selenium/Playwright方案** — 控制飞鸽网页版(im.jinritemai.com)，检测新消息+自动回复

### 飞鸽客服网页版

- URL: `https://im.jinritemai.com/pc_seller_v2/main/workspace`
- 需要登录抖店后台后访问
- 官方机器人仅支持"智能辅助模式"，不支持无人值守

## 推荐方案：Playwright自动化

### 架构

```
1号Linux → Playwright → 飞鸽网页版(im.jinritemai.com)
                         ├── 12个店铺tab（或12个浏览器context）
                         ├── 轮询检测新消息（DOM变化/未读数）
                         └── 自动回复固定文本"客服正在输入中"
```

### 资源消耗对比

| 项目 | DyServer (Wine) | 自写Playwright方案 |
|------|-----------------|-------------------|
| 内存 | 370MB+ (CefSharp) | ~50-80MB/店铺 |
| 依赖 | Wine + .NET + 字体 | Python + Playwright |
| 12店同时 | 1个进程管12店 | 12个浏览器tab |
| 稳定性 | CefSharp经常崩 | 原生Chromium稳定 |
| 维护 | 黑盒，无法改 | 自己代码，随意改 |
| 平台 | 需Wine/QEMU | 纯Linux |

### 技术要点

1. **登录态**：复用12店User Data目录（已有），Playwright `launch_persistent_context` 加载
2. **消息检测**：轮询飞鸽页面的未读消息DOM变化（红点/未读数badge）
3. **自动回复**：在输入框输入文本 → 点发送按钮
4. **防重复**：同一会话只回一次，记录已回复的conversation_id
5. **防死循环**：自己的回复不触发新消息检测（过滤发送者为自己）

### 风险评估（按主人三大风险）

1. **改A坏B** — 独立项目，跟现有系统零耦合 ✅
2. **数据毁灭** — 只读消息+发固定文本，不涉及数据修改 ✅
3. **死循环** — 加防重复回复逻辑（同一会话只回一次），不会死循环 ✅

### 唯一风险

飞鸽网页版如果改版，DOM结构变了需要更新选择器。但飞鸽改版频率不高。

## 实施建议

1. 先做1个店铺的MVP验证
2. 验证消息检测+自动回复的可靠性
3. 扩展到12店
4. 配置systemd自启
5. 可选：加Telegram通知（有新消息时通知主人）

## 相关文件

- DyServer目录（1号Linux）: `/mnt/hdd/DyServer/` (Wine版，已部署)
- DyServer systemd服务: `/etc/systemd/system/dyserver.service`
- 12店User Data: `C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\shop_01~12\User Data`
- VNC访问: `http://192.168.0.194:6080/vnc.html`
