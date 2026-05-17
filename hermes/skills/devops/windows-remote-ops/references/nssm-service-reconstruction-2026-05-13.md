# NSSM Service Reconstruction After Windows Reboot (2026-05-13)

## Context

3号Windows主机(192.168.0.107)因SMB内核驱动(mrxsmb)卡死而重启。重启后发现三个NSSM服务全部损坏——注册表Application参数丢失，服务无法启动。

## Symptoms

- `sc query <ServiceName>` → STATE: STOPPED
- `nssm start <ServiceName>` → 报错或立即退出
- `reg query 'HKLM\SYSTEM\CurrentControlSet\Services\<ServiceName>\Parameters'` → Application键缺失
- 服务ImagePath指向nssm.exe，但nssm找不到要启动的实际程序

## Root Cause

Windows异常重启（因内核驱动卡死强制重启）后，NSSM注册表参数可能丢失。具体表现为`HKLM\SYSTEM\CurrentControlSet\Services\<ServiceName>\Parameters`下的Application/AppDirectory/AppParameters键值被清空。

## Fix: Delete + Reinstall

`nssm set`无法修复空参数（nssm报"not a valid NSSM service"），必须完全删除重建：

```bash
# Step 1: Delete corrupted service
ssh Administrator@192.168.0.107 "sc.exe delete <ServiceName>"

# Step 2: Reinstall with all parameters in one command
ssh Administrator@192.168.0.107 "powershell -Command \"nssm install <ServiceName> '<python_path>' '<script_args>'; nssm set <ServiceName> AppDirectory '<work_dir>'; nssm set <ServiceName> AppStdout '<log_path>'; nssm set <ServiceName> AppStderr '<error_log_path>'; nssm set <ServiceName> AppRotateFiles 1; nssm set <ServiceName> Start SERVICE_AUTO_START; Start-Service <ServiceName>\""
```

## Three Services Reconstructed

### HermesMcpBridge
```bash
ssh Administrator@192.168.0.107 "sc.exe delete HermesMcpBridge"
ssh Administrator@192.168.0.107 "powershell -Command \"nssm install HermesMcpBridge 'C:\Python311\python.exe' 'server.py'; nssm set HermesMcpBridge AppDirectory 'C:\Users\Administrator\.hermes\mcp-bridge'; nssm set HermesMcpBridge AppStdout 'C:\Users\Administrator\.hermes\mcp-bridge\bridge.log'; nssm set HermesMcpBridge AppStderr 'C:\Users\Administrator\.hermes\mcp-bridge\error.log'; nssm set HermesMcpBridge AppRotateFiles 1; nssm set HermesMcpBridge AppRotateBytes 5242880; nssm set HermesMcpBridge Start SERVICE_AUTO_START; Start-Service HermesMcpBridge\""
```
- Verification: `netstat -ano | findstr :9120` → LISTENING

### HermesImageServer
```bash
ssh Administrator@192.168.0.107 "sc.exe delete HermesImageServer"
ssh Administrator@192.168.0.107 "powershell -Command \"nssm install HermesImageServer 'C:\Python311\python.exe' 'hermes_api_server/server.py'; nssm set HermesImageServer AppDirectory 'D:\Users\Administrator\HermesRPG\hermes-windows'; nssm set HermesImageServer Start SERVICE_AUTO_START; Start-Service HermesImageServer\""
```

### OpenClaw-AgentBridge
```bash
ssh Administrator@192.168.0.107 "sc.exe delete OpenClaw-AgentBridge"
ssh Administrator@192.168.0.107 "powershell -Command \"nssm install OpenClaw-AgentBridge 'C:\Python311\python.exe' 'hermes_bridge/server.py'; nssm set OpenClaw-AgentBridge AppDirectory 'D:\Users\Administrator\HermesRPG\hermes-windows'; nssm set OpenClaw-AgentBridge Start SERVICE_AUTO_START; Start-Service OpenClaw-AgentBridge\""
```
- ⚠️ This service got stuck in StartPending. bridge.log was empty. Likely Flask dependency or encoding issue. Non-critical service, skipped.

## Key Lessons

1. **Delete+Reinstall > Repair**: `nssm set` can't fix services whose Parameters key is empty. Always delete first.
2. **Service name ≠ directory name**: HermesImageServer = hermes_api_server/, OpenClaw-AgentBridge = hermes_bridge/
3. **Use PowerShell one-liner**: Chain all nssm commands in a single PowerShell invocation to avoid multiple SSH round-trips
4. **Verify with netstat**: Service status "Running" doesn't guarantee port is listening. Always check `netstat -ano | findstr :<PORT>`
5. **win-tools MCP auto-reconnect**: After 3号 reboot, the Linux-side win-tools MCP server (pid stays alive) will auto-reconnect once Bridge port 9120 is listening again. Wait ~10 seconds after service start.
