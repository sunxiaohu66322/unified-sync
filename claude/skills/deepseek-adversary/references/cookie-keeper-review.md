# Cookie Keeper 保活方案 DeepSeek 对抗审查记录

**审查日期**: 2026-05-07
**方案版本**: cookie_keeper.py v1.0
**审查模型**: DeepSeek v4-pro (reasoning_effort=max)
**审查结果**: 5🔴严重 + 6🟡中等 → **不建议生产部署**

## 核心发现（跨项目通用教训）

### 串行阻塞是自动化巡检系统最危险的架构缺陷
单点卡死(验证码等待)导致全局瘫痪。**任何串行巡检系统必须设计**：
1. 单点超时跳过机制
2. 状态记忆(已报警/待人工/已放弃)
3. 不重复报警(同店同问题只报一次)
4. 全局互斥锁(防巡检重叠)

### Cookie/登录态判定不能只看URL
URL含"login"判定法有假阳性(后台"登录日志"页面)和假阴性(SPA路由/hash路由/风控二次验证)。
**必须双重校验**: URL + 页面特征元素(snapshot检查) + API探测(evaluate调后端接口)。

### 凭据不能硬编码
12店凭据硬编码在脚本中→代码泄露=全线崩溃。必须用加密存储(Windows Credential Manager/AES加密配置)。

### Chrome常驻≠永远不重启
长期不重启→内存泄漏+风控积累。**正确模式**: 定期重启 + storageState恢复(类似Playwright模式)。

## 完整漏洞清单

| # | 严重性 | 漏洞 | 修复方向 |
|---|--------|------|---------|
| 1 | 🔴 | Cookie判定只看URL | URL+snapshot+API三重校验 |
| 2 | 🔴 | 无自动调度 | schtasks定时+文件锁 |
| 3 | 🔴 | 验证码死锁串行队列 | 超时跳过+状态记忆+不重复报警 |
| 4 | 🔴 | 验证码窗口RDP不可见 | 检测活动会话ID+psexec注入 |
| 5 | 🔴 | 凭据明文存储 | Credential Manager/AES加密 |
| 6 | 🟡 | Chrome健康检查缺失 | CDP心跳+自愈重启 |
| 7 | 🟡 | User Data独占保护缺失 | 启动前扫描进程命令行 |
| 8 | 🟡 | 串行耗时>2h易重叠 | 互斥锁+执行时间<间隔一半 |
| 9 | 🟡 | Chrome常驻资源泄漏 | 定期重启+storageState恢复 |
| 10 | 🟡 | 邮箱登录选择器脆弱 | 多层回退策略+修复trim bug |
| 11 | 🟡 | 额外登录步骤未覆盖 | 每步超时+失败计数+人工标记 |

## 审查方法论

1. **GitHub方案搜集**: 搜索cookie keepalive + storageState，发现Playwright storageState模式
2. **DeepSeek max reasoning**: 8221字符推理链 + 4374字符审查报告
3. **8维度攻击**: 逻辑漏洞/边界条件/隐含假设/实施风险/回滚方案/副作用/数据安全/单调递增假设
4. **历史教训注入**: 8条已知陷阱纳入上下文

详细漏洞描述和修复方案见 doudian-browser-manager skill 的同名reference文件。
