# 系统稳定性加固方案审查记录（2026-05-10）

## 背景
主人反馈：搭建的服务端口"做着做着就挂掉了"，严重影响Claude Code和Hermes进程。经诊断修复3个问题后，将剩余优化方案送DeepSeek三轮对抗审查。

## 已修复问题
1. 3号WinRM挂：MsQuic驱动1056→HTTP.sys起不来→`sc config http depend= /`移除依赖→5986恢复
2. SSH保活未配：已加ClientAliveInterval=30(服务端)+ServerAliveInterval=15(客户端)
3. WinRM认证失败：密码不匹配→重设→Basic认证恢复

## 三轮审查关键发现

### 第一轮：方案A/B/C风险评估
- 方案A（保守优化）：5步零风险操作，建议立即执行
- 方案B（中等优化）：SSH隧道守护+统一监控，风险可控
- 方案C（激进优化）：Hermes内存限制+Tailscale，不建议做
- 额外发现：Redis内存溢出、Ollama模型吃内存、日志轮转不充分

### 第二轮：5个🔴高危漏洞
1. **步骤2（Windows SSH保活）重启sshd断连** → 服务完全不可用
2. **步骤6（SSH隧道守护）密码登录无法自动重连** → 隧道替换后永久中断
3. **执行顺序错误** → 断连后无法继续后续操作
4. **健康监控重试间隔未定义** → 报警延迟不可控
5. **磁盘清理误删** → `docker system prune -a`删正在使用的镜像

### 第三轮：1个🔴高危漏洞（最关键）
**sshd重启会断开所有SSH连接，包括"备用"连接！**

这是方案方最危险的认知错误——以为"先建备用SSH连接，再重启sshd"是安全的。实际上Windows OpenSSH的`net stop sshd`会杀死所有sshd子进程，所有已建立的SSH会话同时断开。

**修复**：3号Windows SSH保活——不改服务端sshd_config，改用客户端保活（`~/.ssh/config`加`ServerAliveInterval=15`）

## 最终定稿方案

### Phase 1：零风险操作（不会断连）
1. 给5个Restart=no的服务加Restart=always（systemctl edit drop-in）
2. 提高ulimit到65536（limits.conf + systemd LimitNOFILE）
3. 禁用drift-scan crontab
4. 磁盘清理（journalctl --vacuum-size=2G + docker system prune不加-a）
5. 健康监控脚本（指数退避重试+双通道报警）
6. Windows HTTP.sys兜底（确认AUTO_START+计划任务开机120秒后检查WinRM）

### Phase 2：建立备用通道
7. 配置3号Windows SSH密钥登录（icacls严格设权限）
8. 验证密钥登录

### Phase 3：断连操作（有备用通道保护）
9. 3号Windows SSH保活——用客户端保活替代服务端修改
10. SSH隧道systemd守护（密钥登录后新建service，并行建立→迁移→清理旧mux）

### 不执行
- Hermes内存硬限制（可能OOM杀关键服务）
- Tailscale/Headscale（引入新组件，与Docker网络可能冲突）

## 方法论收获

### 执行顺序铁律
**所有断连操作放在最后，先建立备用通道。** 核心原则：
1. 先完成所有不中断连接的操作
2. 建立备用通道（密钥登录等）
3. 最后执行断连操作

### sshd重启认知陷阱
"备用SSH连接"在sshd重启后也会断开——这是最常见的错误假设。Windows/Linux都如此。正确做法：
- 用客户端保活替代服务端配置修改
- 如果必须修改服务端，通过WinRM/RDP等非SSH通道执行
- 或预创建"安全网"计划任务（5分钟后自动恢复）

### docker system prune安全用法
- `docker system prune`（不加-a）：只清停止的容器和未使用的网络，安全
- `docker system prune -a`：删所有未被容器引用的镜像，回滚时需重新拉取，有风险
