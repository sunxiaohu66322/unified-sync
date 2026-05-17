# BrowserClaw Bridge 项目状态与路线图

> 最后更新: 2026-05-07 20:00

## 已完成

| 阶段 | 内容 | 版本 |
|------|------|------|
| Step1 | 精简大页面（enhancedSnapshot/scrollSnapshot/SnapshotSession分页） | v1.2 |
| Step2 | 结构化错误码+Agent层决策（6种异常类+retryHint） | v1.3 |
| Step3 | 操作录制回放（Recorder/Player，敏感字段脱敏，多级ref匹配） | v1.3 |
| Stealth | 13项反检测补丁+Anti-Bot挑战检测+原子操作 | v1.4 |
| v2.0架构 | 常驻Chrome+CDP连接模式（浏览器不随Python退出） | v2.0 |
| v2.1 Bridge | click_at_xy+fill_input+drag+vision_click降级链+domain skills | v2.1 |
| 抖店浏览器管理 | doudian_manager.py（12店独立User Data目录） | v8.4 |
| ShopBrowserManager | 单实例+店铺URL切换，串行操作 | v1.0 |
| DouyinShopClient | 安全操作包装器（违规检查/批量下架/改价） | v1.0 |
| 豆包启动脚本 | doubao_browser_v2.py（常驻Chrome+渐进响铃+登录态监控） | v2.0 |
| 小猪授权流程 | 12店shopId映射+授权URL+功能URL | ✅ |
| Session 0问题 | schtasks /IT方案验证通过 | ✅ |
| ocbot评估 | 不推荐切换，BrowserClaw路线更轻量可维护 | ✅ |
| 1号VNC桌面 | Xfce+TigerVNC+noVNC，端口5901/6080，用户确认可用 | ✅ |
| 1号双层防火墙修复 | iptables+nftables双层，5901/6080已放行 | ✅ |
| L0记忆转存 | MEMORY.md从2193→499字符，详细事实转存Phoenix L1 | ✅ |

## 待完成（按优先级）

### 1. Cookie保活巡检 🔴 最紧迫
- Cookie约3天过期，需≤48小时巡检
- 需要定时保活cronjob
- 登录过期自动通知主人（渐进响铃+弹窗）
- 当前3号只有shop_03的Chrome在运行（CDP 19303）

### 2. 1号Linux Chrome启动 🔴 阻塞项
- Chrome DEB已安装在1号(/usr/bin/google-chrome-stable)
- VNC桌面(:1)已搭建，noVNC(6080)用户确认可用
- Chrome在VNC display上启动失败，待加--no-sandbox验证
- 一旦解决，1号成为浏览器自动化主阵地（无Session 0问题）

### 3. shop_03邮箱登录切换修复
- BrowserClaw snapshot漏掉"邮箱登录"switch（无ARIA role的纯div）
- 需用click_by_text()降级或vision_click降级链
- 登录页默认手机登录，邮箱登录Switch在其旁边

### 4. 豆包自动化模块
- 从Playwright原生API改造为BrowserClaw Bridge
- 新增`addCookies`和`evaluate`两个action
- 提示词校正：方案C（简短指令：直接发链接+提取文案）
- 回复完成判定：找"复制"按钮
- 登录方式：手机号+验证码（不要抖音一键登录！）

### 5. Step4: 多标签页管理
- BrowserClaw目前没有tab切换API（`activate_page`不存在）
- 多店铺场景需要同时开多个tab
- 需要研究BrowserClaw如何处理多tab的ref作用域

### 6. Step5: 抖店业务深度结合
- ShopBrowserManager和DouyinShopClient已写好但未实战验证
- 需要跑通：登录→小猪切换→违规检查→批量操作 完整流程
- 验证12店小猪管理器切换功能

### 7. 项目清理
- 3号节点上有大量测试脚本需归档/删除
- 文件列表：bc_check_captcha.py, bc_check_captcha2.py, bc_check_tabs.py, bc_debug2.py, bc_debug_match.py, bc_integration_test.py, bc_login_test.py, bc_nav_home.py, bc_recorder_test.py, auto_login_shop01.py, batch_login.py, batch_login_chrome.py 等

## 当前3号节点运行状态

- Chrome: shop_03运行中（CDP 19303, Session 1可见）
- 12个shop_XX目录已创建
- doubao_profile目录已创建
- BrowserClaw npm v0.19.0 全局安装
- Edge (NSSM服务, CDP 9224): Session 0, 验证码弹窗不可见

## 1号节点运行状态

- VNC: display :1, port 5901, noVNC port 6080 (用户确认可用)
- Chrome: DEB包已安装，VNC桌面启动失败(待修复)
- Chromium: snap包已安装(备选)
- 防火墙: 5901/6080已在iptables+nftables放行

## 关键决策记录

1. 不用ocbot，用BrowserClaw（轻量、可维护、不绑生态）
2. 浏览器常驻不关闭（后续需CDP交互）
3. 每店独立User Data目录（防SingletonLock冲突+登录态隔离）
4. schtasks /IT是唯一可靠的Session 1启动方式
5. 豆包登录用手机号+验证码，不用抖音一键登录
6. 12店全在小猪管理器里，1个账号操作所有店
7. ShopBrowserManager方案A（单实例+店铺URL切换，不做并发）
8. 1号Linux桌面作为浏览器自动化主阵地（绕开3号Session 0问题）
9. L0记忆满了转存到Phoenix L1，L0只保留索引指针+铁律
