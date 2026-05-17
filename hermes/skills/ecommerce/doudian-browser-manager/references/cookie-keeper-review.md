# Cookie Keeper 保活方案 DeepSeek 对抗审查记录

**审查日期**: 2026-05-07
**方案版本**: cookie_keeper.py v1.0
**审查模型**: DeepSeek v4-pro (reasoning_effort=max)
**审查结果**: 5🔴严重 + 6🟡中等 + 🟢轻微若干 → **不建议生产部署**

## 方案概述

cookie_keeper.py v1.0 — 基于BrowserClaw Bridge v2.1的12店Cookie保活巡检脚本。
- 串行巡检12店，每店检查CDP端口→连接→导航→检查URL含"login"→过期则自动登录
- 登录流程：click_by_text('邮箱登录') → fill_input() → click_by_role('checkbox') → click_by_text('登录') → detect_challenge() → 企业选择
- CLI: check(全店), keepalive SHOP_KEY(单店), status(快速状态)
- 部署: C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\cookie_keeper.py

## 🔴 严重漏洞

### 1. Cookie有效性判定逻辑不可靠
- **当前**: 仅以URL含"login"判定过期
- **问题**: 
  - 抖店SPA路由可能用/signin、/auth或hash路由，不含"login"
  - 后台页面URL也可能含"login"（如"登录日志"）→ 假阳性
  - 风控二次验证时URL不变，Cookie看似有效实则无法操作
- **修复**: 双重校验 — URL检查 + snapshot检查页面特征元素(登录按钮/输入框) + evaluate调API探测

### 2. 缺少自动化调度机制
- **当前**: 只有CLI命令，无定时触发
- **问题**: ≤48h承诺完全依赖人工记忆
- **修复**: schtasks注册定时任务(每12h) + 文件锁防实例重叠

### 3. 验证码等待死锁串行队列
- **当前**: 遇GeeTest → start_alarm() → 轮询10分钟
- **问题**: 
  - 主人不在→10分钟超时→后续所有店铺被阻塞→一店卡死全群崩
  - 超时后下次巡检又触发验证码→无限循环报警
- **修复**: 
  - 超时后记录"待人工处理"状态，跳过本店继续后续
  - 下次巡检发现该状态且Cookie仍无效→跳过不报警，仅汇总日志
  - 报警多元化：Windows弹窗 + 企业微信/邮件
  - 最大人员介入窗口2小时

### 4. 验证码窗口对远程桌面不可见风险
- **当前**: schtasks /IT在Session 1启动Chrome
- **问题**: RDP登录可能创建新会话(Session 2/3)，/IT仅指定Session 1
- **修复**: 
  - 启动前检测当前活动用户会话ID并一致
  - 或用psexec -i 1 -d注入
  - 或CDP截图转发验证码到远程浏览器查看

### 5. 凭据明文存储风险
- **当前**: 邮箱/密码硬编码在脚本中
- **问题**: 代码泄露→12家店凭据全部暴露
- **修复**: Windows Credential Manager 或 AES加密配置文件，运行时解密；禁止日志输出密码

## 🟡 中等漏洞

### 6. Chrome实例健康检查缺失
- is_chrome_running只检测端口，进程假死时仍认为正常
- 修复: CDP连接后先发Browser.getVersion确认响应；连续失败则kill+重启

### 7. User Data目录独占保护缺失
- 同目录启动第二个Chrome→数据库损坏
- 修复: 启动前扫描Chrome进程命令行确保目标user-data-dir未被占用

### 8. 全店掉线时串行耗时>2小时，易重叠
- 12店×10分钟(含验证码等待)>120分钟，若巡检间隔1小时则重叠
- 修复: 全局互斥锁(_lockfile) + 最长执行时间<巡检间隔一半

### 9. Chrome常驻资源泄漏与风控
- 长期不重启→内存/句柄泄漏(Playwright #15400证实)
- 同IP长时间登录12店不重建连接→触发风控
- 修复: 定期(每天)关闭Chrome→从state.json恢复(storageState模式)

### 10. 邮箱登录切换依赖脆弱选择器
- click_by_text('邮箱登录')依赖snapshot，trim bug可能导致失败
- 修复: 增加回退策略(evaluate修改React state / CSS选择器)；修复trim bug

### 11. 登录流程额外步骤未覆盖
- 抖店可能突然要求短信验证/滑块/安全密码
- 修复: 每步设30秒超时，超时截取snapshot+记录日志→强制回到导航→累积失败>X次标记"需人工处理"

## 🟢 轻微/改进

- 无标准日志系统→排查困难
- shop_10~12首次登录未特殊处理(可能缺企业选择/安全认证)
- 无回滚/备份方案→建议定期备份User Data或每日导出state.json
- 网络超时缺失→导航/CDP命令应有超时
- 同一IP多店操作风控→配合代理或合理间隔

## 借鉴 Playwright 最佳实践

- **storageState保存/恢复**: 定期将Cookie+localStorage保存到独立JSON，重启Chrome时通过CDP注入恢复
- **定期重启策略**: 每12小时kill全部Chrome并重新启动+恢复storageState，防内存泄漏+模拟正常人类操作
- **CDP模式下storageState恢复**: 需额外处理(Playwright MCP issue #983证实是已知痛点)

## 修复优先级

1. 🔴漏洞3(验证码死锁) — 最紧急，一店卡死全群崩
2. 🔴漏洞2(自动调度) — 没有调度整个方案价值为零
3. 🔴漏洞1(Cookie判定) — 误判导致保活失败
4. 🟡漏洞6(Chrome健康检查) — 假死进程无法自愈
5. 🟡漏洞8(互斥锁) — 重叠执行导致混乱
6. 其余按严重性排序

## 审查方法论笔记

本次审查使用了以下方法：
1. **GitHub方案搜集**: 搜索cookie keepalive + storageState相关方案，发现Playwright storageState模式
2. **DeepSeek max reasoning**: 8221字符推理链 + 4374字符审查报告
3. **8维度攻击**: 逻辑漏洞/边界条件/隐含假设/实施风险/回滚方案/副作用/数据安全/单调递增假设
4. **历史教训注入**: 将8条已知陷阱纳入审查上下文，避免重复犯错

关键发现模式：**串行阻塞是自动化巡检系统最危险的架构缺陷** — 单点卡死导致全局瘫痪，必须设计超时跳过+状态记忆机制。
