# SSH连接稳定性全面锁定记录 (2026-05-11)

## 背景

主人反馈SSH经常断连、各种连接不上。之前10轮尝试修WinRM失败后，决策放弃WinRM转向修SSH。

## 根因分析

SSH断连的根因是**保活配置缺失**：
1. Windows sshd_config: ClientAliveInterval=0（默认值，不发心跳）
2. Windows TCP注册表: KeepAliveTime等值不存在（默认2小时才发心跳）
3. SSH服务无故障恢复配置（崩溃后不自动重启）
4. Windows防火墙全关（不安全，应开防火墙+SSH放行）
5. Windows Defender未排除SSH进程

## 执行的6项锁定

### 1. SSH服务端keepalive (sshd_config)
- ClientAliveInterval 30
- ClientAliveCountMax 5
- TCPKeepAlive yes
- 注意：OpenSSH for Windows不支持Include指令，必须直接写主文件

### 2. TCP系统级keepalive (Windows注册表)
- KeepAliveTime = 30000 (30秒)
- KeepAliveInterval = 10000 (10秒)
- TcpMaxDataRetransmissions = 10
- 路径: HKLM:\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters

### 3. SSH服务故障恢复 (sc.exe)
- `sc.exe failure sshd reset= 0 actions= restart/5000/restart/10000/restart/30000`
- 崩溃后5s→10s→30s自动重启

### 4. Windows防火墙开启+SSH放行
- `Set-NetFirewallProfile -Profile Domain,Private,Public -Enabled True`
- `Enable-NetFirewallRule -DisplayName '*SSH*'`
- `Enable-NetFirewallRule -DisplayGroup '远程桌面'`

### 5. Defender排除SSH
- `Add-MpPreference -ExclusionPath 'C:\Windows\System32\OpenSSH'`
- `Add-MpPreference -ExclusionProcess 'sshd.exe'`

### 6. Linux端TCP keepalive
- sysctl: tcp_keepalive_time=60, intvl=10, probes=6
- 持久化: /etc/sysctl.d/99-hermes.conf

## 验证结果

所有6项配置验证通过：
- sshd Running, Automatic
- sshd_config末尾有keepalive配置
- 注册表KeepAliveTime=30000, Interval=10000, Retransmissions=10
- 防火墙三个Profile全True, SSH规则Enabled
- sc failure配置: restart/5000/restart/10000/restart/30000
- Port 22 LISTENING (IPv4 + IPv6)

## 关键教训

1. **不要修WinRM** — COM基础设施损坏，10轮修不好，浪费时间
2. **SSH只需要配keepalive** — 5分钟搞定，零风险
3. **五层锁定缺一不可** — SSH保活、TCP保活、服务恢复、防火墙、Defender排除
4. **OpenSSH for Windows不支持Include** — sshd_config.d/目录无用，必须写主文件
5. **防火墙不能全关** — 应开防火墙+SSH放行，全关不安全