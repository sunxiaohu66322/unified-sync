# 浏览器操控优化方案（v3 最终版）

经过3轮 DeepSeek 对抗审查定稿。解决3号Windows工作站浏览器操控的三大痛点：连不上、过不了（验证码/反检测）、不稳定（AI每次重新理解页面）。

## 技术栈全景（来自视频学习）

```
AI层：Midscene（视觉定位）/ Browser-Use（LLM智能体）
↑
自动化引擎：Playwright / Puppeteer（DOM定位）
↑
底层协议：CDP（Chrome DevTools Protocol）
↑
浏览器内核：Chromium
↑
标准化接口：MCP → 对接所有大模型
```

| 工具 | 定位 | 核心原理 | 适用场景 |
|------|------|----------|----------|
| CDP | 底层协议 | WebSocket远程控制 | 协议研究、二次开发 |
| Playwright | 传统自动化 | DOM定位+自动等待 | 测试、常规爬虫 |
| Midscene | AI视觉自动化 | 多模态视觉理解 | 复杂页面、小程序、视频号 |
| Browser-Use | AI智能体 | LLM规划+视觉执行 | 复杂流程、AI代操作 |
| MCP | 标准化接口 | 统一工具封装 | AI助手集成、企业级 |
| OpenCLI | 网站CLI化 | Chrome扩展+API拦截 | 网站/SaaS操作确定性化 |
| CLI-Anything | 本地软件CLI化 | 源码分析+生成CLI | 本地桌面软件 |

**OpenCLI vs CLI-Anything 核心区别**：
- OpenCLI：从网站/Electron切入，Chrome扩展拦截API，零LLM成本，复用浏览器登录态
- CLI-Anything：从本地软件切入，源码分析生成CLI，调用原生引擎

## 三层优化方案

### 第一层：基础设施加固（解决"连不上"）

**现状问题**：Playwright MCP断连、1号→3号链路5跳（SSH→Bridge→大脑→Playwright→Chrome）

**方案：3号部署 browser-use Web UI**

- GitHub: browser-use/web-ui (15.9k stars)
- 部署：Python venv + NSSM服务
- 运行账户：低权限 `browser_svc`（不用Administrator）
- 网络：仅监听 127.0.0.1:8766
- 认证：Bearer Token（32字节hex，存1号 ~/.hermes/.env）
- 1号访问：SSH端口转发 + Bearer Token
- 健康检查：SSH执行 `tasklist | findstr browser-use`（不额外开端口）
- 保留 Playwright MCP 作为备用通道

**控制链路对比**：
- 现在：1号→SSH→Bridge→大脑→Playwright→Chrome（5跳）
- 优化后：1号→SSH隧道→browser-use Web UI→Chrome（3跳）

### 第二层：反检测与验证码（解决"过不了"）

**方案：AdsPower 反指纹浏览器**

- 每个店铺一个独立配置文件，独立浏览器指纹
- 内置CDP接口，Playwright/browser-use可直接连接
- 每个配置文件绑定独立代理（12店12个不同IP）
- 免费版5个配置文件，12店需付费版（~$9/月）
- 运行账户：独立 `adspower_svc`（与browser_svc隔离）

**AdsPower API安全加固**：
- API监听 127.0.0.1:50325
- Windows防火墙IPsec策略：只允许browser_svc账户下进程访问
- 本地防火墙阻止非127.0.0.1来源
- 1号通过SSH隧道调用

**代理安全（本地代理网关模式）**：
- 在3号启动本地SOCKS5代理网关（gost），监听127.0.0.1:10800-10811
- AdsPower每个配置文件指向对应本地端口
- 代理网关配置文件用AES-256加密存储，密钥用Windows DPAPI绑定到adspower_svc
- AdsPower只看到127.0.0.1:xxxx，真实代理凭据不暴露
- **代理网关必须添加SOCKS5认证**，凭据仅存储在AdsPower配置内

**验证码处理策略**：
1. 优先避免触发（反指纹+住宅代理+操作节奏控制）
2. 人工介入：
   - 主人在电脑旁 → Windows本地弹窗通知，主人直接在3号桌面手动处理
   - 主人不在 → 截图用PGP公钥加密后通过Telegram Bot发送，主人手机私钥解密
   - 公钥部署：C:\keys\master_pub.asc，仅browser_svc可读
   - 私钥仅在主人设备，3号不存储
3. 第三方打码（暂不实施）

### 第三层：操作确定性提升（解决"不稳定"）

**方案：CDP拦截抖店API → 生成确定性CLI**

不用OpenCLI Chrome扩展（供应链风险），改用CDP按需拦截：

1. 通过Playwright CDP会话监听网络请求（`page.on('request')` / `page.on('response')`）
2. 抓取抖店API端点、参数格式、认证方式
3. 保存为JSON Schema定义文件
4. 生成Python CLI封装（Click框架），直接调用抖店API
5. 认证令牌从AdsPower浏览器会话动态获取，不硬编码

**优势**：零LLM成本、完全确定性、自有代码无供应链风险

**Cookie持久化管理**：
- AdsPower内建Cookie管理，每6小时自动打开店铺首页保活
- EFS加密 + NTFS权限 + 组策略限制剪贴板重定向

**操作录制与回放**：
- 高频操作录制成YAML工作流
- 动态参数（CSRF token等）从API响应实时获取
- YAML文件NTFS权限保护

```yaml
workflow: check_violations
steps:
  - action: api_call
    endpoint: /api/v1/violation/list
    method: POST
    static_params:
      shop_id: "${SHOP_ID}"
      page_size: 50
    dynamic_params:
      - source: previous_response
        path: $.data.csrf_token
        target: headers.X-CSRF-Token
```

## 安全架构

| 加固项 | 措施 |
|--------|------|
| 双账户隔离 | browser_svc + adspower_svc，互不可访问对方数据 |
| API认证 | AdsPower API IPsec限制 + browser-use Web UI Bearer Token |
| 代理安全 | 本地代理网关 + DPAPI加密 + SOCKS5认证 |
| Cookie保护 | EFS加密 + NTFS权限 + 组策略限制剪贴板 |
| 截图安全 | PGP加密后发Telegram，私钥只在主人设备 |

## 实施步骤

| 步骤 | 内容 | 时间 |
|------|------|------|
| 1 | 3号创建双账户 + 安装AdsPower + 12店配置 + 代理网关 | 1天 |
| 2 | 3号部署browser-use Web UI + Token认证 | 1天 |
| 3 | CDP拦截抖店API → 生成CLI | 2-3天 |
| 4 | 验证码通知通道（弹窗 + PGP加密Telegram） | 0.5天 |
| 5 | 录制高频操作 → YAML工作流 | 持续 |

## 月成本

| 项目 | 费用 |
|------|------|
| AdsPower付费版 | ~$9/月 |
| 住宅代理（12条） | ~$30-60/月 |
| 其他 | 免费（开源） |
| **合计** | **~$39-69/月** |

## DeepSeek审查记录

- v1：2个🔴严重（AdsPower API无认证暴露 + 健康检查信息泄露）+ 2个🟠高危
- v2：2个🔴严重（AdsPower API本地无认证 + Telegram截图无E2E加密）+ 2个🟠高危
- v3：0个🔴严重，2个🟠高危（代理网关无认证 + AES密钥管理未明确用DPAPI）
- 结论：✅ 条件性审查通过，完成2项🟠加固后可达生产安全标准

## 推荐组合

| 场景 | 推荐方案 |
|------|---------|
| 日常批量操作（12店违规排查等） | CDP拦截生成的CLI + AdsPower反指纹浏览器 |
| 复杂一次性任务（新功能探索） | browser-use Web UI + MiniMax快模型 |
| 简单数据抓取 | Playwright headless（1号Linux直接跑） |
| 需要登录态的操作 | AdsPower配置文件 + Cookie自动保活 |
