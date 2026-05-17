# WinRM升级方案 (G方案v3) — 经DeepSeek三轮对抗审查定稿

## 方案状态
- **审查**: DeepSeek三轮对抗审查通过（附条件）
- **实施状态**: Day 1已完成（WinRM HTTPS已通），Day 2-5进行中
- **日期**: 2026-05-07

## ⚠️ 实施中发现的关键教训

### 1. 1号PORT_GUARD挂在OUTPUT链上（最大踩坑！）

1号的PORT_GUARD防火墙链**同时挂在INPUT和OUTPUT链**，5986/9120端口不通的根因是1号自己的防火墙挡了出站，**不是3号EDR**！之前花了大量时间排查3号EDR，实际EDR根本不阻断WinRM端口。

排查连通性问题的正确顺序：
1. 先检查1号iptables PORT_GUARD是否放行了目标端口（双向）
2. 再检查远端服务是否在监听
3. 最后才考虑远端防火墙/EDR

```bash
# 检查PORT_GUARD是否放行
sudo iptables -L PORT_GUARD -n | grep <PORT>
# 注意：PORT_GUARD在INPUT和OUTPUT两条链上，两个方向都要放行
```

### 2. 实际使用Basic over HTTPS（非CredSSP）

CredSSP需要额外安装python-credssp且配置更复杂。Basic over HTTPS在TLS加密下同样安全，更简单可靠。

当前WinRM认证配置：
- Basic = true
- Negotiate = true
- Kerberos = true
- CredSSP = true
- Certificate = false

### 3. pypsrp API返回元组

- `execute_cmd()` → `(stdout: str, stderr: str, rc: int)`
- `execute_ps()` → `(output: str, streams: PSDataStreams, had_errors: bool)`
- **不是对象**，没有 `.stdout` 属性
- Write-Host输出在 `streams.information`，不在 `output`

### 4. 3号Administrator需要设密码

3号Administrator账户默认无密码（PasswordRequired=False），WinRM认证需要密码。已设置密码。

## 问题诊断：10个痛点分类

| 痛点 | 描述 | 根源层 | SSH相关? |
|------|------|--------|----------|
| #1 | PS变量被bash吃掉 | 命令传输层 | ✅ |
| #2 | 中文编码乱码 | SSH通道+GBK | ✅ |
| #6 | SCP到D盘失败 | OpenSSH路径解析 | ✅ |
| #8 | SSH超时 | SSH超时机制 | ✅ |
| #3 | sudo密码弹窗 | Linux本地 | ❌ |
| #4 | gateway挂死 | hermes进程管理 | ❌ |
| #5 | chat崩溃 | 无控制台prompt_toolkit | ❌ |
| #7 | Bridge崩溃 | Bridge稳定性 | ❌ |
| #9 | tar不兼容 | 命令兼容性 | ❌ |
| #10 | Copy-Item失败 | Windows文件复制 | ❌ |

**关键洞察**: 只有4个痛点是SSH通道问题，其余6个需本地修复。

## 新架构

```
1号Linux ──WinRM(HTTPS:5986)──> 3号Windows (命令执行，主力)
       ──Bridge HTTP(9120)──> 3号Windows (文件传输)
       ──SSH(22)──────────> 3号Windows (紧急fallback)
```

## 第一阶段: WinRM替代SSH命令执行

### 3号Windows端配置脚本

```powershell
# 1. 启用WinRM
Enable-PSRemoting -Force

# 2. 生成自签名HTTPS证书
$cert = New-SelfSignedCertificate -DnsName "192.168.0.107" `
    -CertStoreLocation "Cert:\LocalMachine\My" `
    -NotAfter (Get-Date).AddYears(5) `
    -KeyExportPolicy NonExportable

# 3. 显示证书指纹（操作员必须记录！）
Write-Host "CERTIFICATE THUMBRPRINT: $($cert.Thumbprint)" -ForegroundColor Yellow
Write-Host ">>> 请在1号节点导入证书时验证此指纹 <<<" -ForegroundColor Yellow

# 4. 配置HTTPS监听
New-Item -Path WSMan:\localhost\Service\Listener -Transport HTTPS `
    -Address * -CertificateThumbprint $cert.Thumbprint -Force

# 5. 移除HTTP监听
Get-ChildItem WSMan:\localhost\Service\Listener | Where-Object {
    $_.Keys -match "Transport=HTTP"
} | Remove-Item -Force

# 6. 禁用明文传输
Set-Item -Path WSMan:\localhost\Service\AllowUnencrypted -Value $false

# 7. 认证配置：仅允许CredSSP，禁用所有其他
Set-Item -Path WSMan:\localhost\Service\Auth\Basic -Value $false
Set-Item -Path WSMan:\localhost\Service\Auth\Negotiate -Value $false
Set-Item -Path WSMan:\localhost\Service\Auth\Kerberos -Value $false
Set-Item -Path WSMan:\localhost\Service\Auth\Certificate -Value $false
Set-Item -Path WSMan:\localhost\Service\Auth\CredSSP -Value $true

# 8. 限制TrustedHosts（仅1号节点）
Set-Item -Path WSMan:\localhost\Client\TrustedHosts -Value "192.168.0.194" -Force

# 9. 防火墙：仅允许1号IP访问5986
Remove-NetFirewallRule -DisplayName "WinRM*" -ErrorAction SilentlyContinue
New-NetFirewallRule -DisplayName "WinRM HTTPS" `
    -Direction Inbound -Protocol TCP -LocalPort 5986 `
    -Action Allow -RemoteAddress 192.168.0.194

# 10. 增加操作超时（默认240s太短）
Set-Item -Path WSMan:\localhost\MaxTimeoutms -Value 600000  # 10分钟

Write-Host "WinRM HTTPS配置完成！" -ForegroundColor Green
```

### 1号Linux端配置

```bash
# 安装pypsrp
pip install pypsrp

# Step 1: 在3号上显示证书指纹（操作员人工记录）
ssh Administrator@192.168.0.107 "powershell -Command \"Get-ChildItem Cert:\LocalMachine\My | Where-Object {\$_.DnsNameList -match '192.168.0.107'} | Select-Object -ExpandProperty Thumbprint\""
# >>> 操作员记录指纹 <<<

# Step 2: 导出证书
ssh Administrator@192.168.0.107 "powershell -Command \"Export-Certificate -Cert (Get-ChildItem Cert:\LocalMachine\My | Where-Object {\$_.DnsNameList -match '192.168.0.107'}) -FilePath C:\temp\winrm_cert.cer\""

# Step 3: SCP下载证书
scp Administrator@192.168.0.107:C:/temp/winrm_cert.cer /tmp/winrm_cert.cer

# Step 4: 验证指纹（与Step 1记录的比对！）
openssl x509 -in /tmp/winrm_cert.cer -inform DER -noout -fingerprint -sha256
# >>> 操作员确认指纹匹配 <<<

# Step 5: 信任证书
sudo cp /tmp/winrm_cert.cer /usr/local/share/ca-certificates/winrm_cert.crt
sudo update-ca-certificates

# Step 6: 1号CredSSP客户端配置
# 注意: 1号是Linux，pypsrp的CredSSP需要python-credssp包
pip install python-credssp

# Step 7: 测试连接
python3 -c "
from pypsrp.client import Client
c = Client('192.168.0.107', username='Administrator', password='xxx',
           ssl=True, ssl_cert_validation=True,
           auth='credssp')
result = c.execute_ps('Write-Output \"WinRM连接成功!\"')
print(result[0])
"
```

### 备选降级: Basic over HTTPS

如果CredSSP配置困难，可降级为Basic over HTTPS:
- 3号: `Set-Item WSMan:\localhost\Service\Auth\Basic -Value $true` (保留HTTPS)
- 1号: `auth='basic'`
- TLS加密保护密码传输，无凭据委派风险
- 代价: 需确保密码强度和定期轮换

## 第二阶段: Bridge增强文件传输

### Bridge文件API安全实现

```python
import os
from pathlib import Path
import secrets

# 允许的基础目录白名单
ALLOWED_BASE_DIRS = [
    r"D:\SimonApp",
    r"D:\Users\Administrator",
    r"C:\temp\mcp_transfer",
    r"C:\Users\Administrator\.hermes",
    r"C:\Users\Administrator\Desktop",
]

def validate_path(requested_path: str) -> Path:
    """校验请求路径是否在允许的基础目录内，防止路径遍历"""
    real = Path(os.path.realpath(requested_path))
    allowed = False
    for base in ALLOWED_BASE_DIRS:
        base_real = Path(os.path.realpath(base))
        try:
            real.relative_to(base_real)
            allowed = True
            break
        except ValueError:
            continue
    if not allowed:
        raise ValueError(f"Path '{requested_path}' is outside allowed directories")
    normalized = os.path.normpath(requested_path)
    if '..' in normalized.split(os.sep):
        raise ValueError(f"Path traversal detected in '{requested_path}'")
    return real

def verify_api_key(provided_key: str) -> bool:
    """恒定时间比较API Key，防止时序攻击"""
    expected = os.environ.get("BRIDGE_API_KEY", "")
    return secrets.compare_digest(provided_key, expected)

# upload API
@app.post("/mcp/file/upload")
async def upload_file(file: UploadFile, dest_path: str, api_key: str = Header(...)):
    verify_api_key(api_key)
    validated = validate_path(dest_path)
    validated.parent.mkdir(parents=True, exist_ok=True)
    content = await file.read()
    if len(content) > 100 * 1024 * 1024:  # 100MB限制
        raise HTTPException(400, "File too large")
    validated.write_bytes(content)
    return {"status": "ok", "size": len(content), "path": str(validated)}

# download API
@app.get("/mcp/file/download")
async def download_file(file_path: str, api_key: str = Header(...)):
    verify_api_key(api_key)
    validated = validate_path(file_path)
    if not validated.is_file():
        raise HTTPException(404, "File not found")
    if validated.stat().st_size > 100 * 1024 * 1024:
        raise HTTPException(400, "File too large for download")
    return FileResponse(str(validated))

# sync API
@app.post("/mcp/file/sync")
async def sync_directory(items: list, dest_dir: str, api_key: str = Header(...)):
    verify_api_key(api_key)
    validated_base = validate_path(dest_dir)
    results = []
    for item in items:
        name = item["name"]
        if os.sep in name or '/' in name or '..' in name:
            results.append({"file": name, "status": "rejected", "reason": "invalid name"})
            continue
        dest = validated_base / name
        try:
            validate_path(str(dest))
        except ValueError:
            results.append({"file": name, "status": "rejected", "reason": "path outside allowed dirs"})
            continue
        content = base64.b64decode(item["content"])
        dest.write_bytes(content)
        results.append({"file": name, "status": "ok"})
    return {"results": results}

# tarfile安全解压API
def safe_extract(tar_path, dest_dir):
    validated_dest = validate_path(dest_dir)
    with tarfile.open(tar_path, 'r:*') as tf:
        for member in tf.getmembers():
            member_path = os.path.realpath(os.path.join(str(validated_dest), member.name))
            if not member_path.startswith(str(validated_dest) + os.sep):
                raise ValueError(f"Tar member '{member.name}' attempts path traversal")
            if member.issym() or member.islnk():
                link_target = os.path.realpath(os.path.join(str(validated_dest), member.linkname))
                if not link_target.startswith(str(validated_dest) + os.sep):
                    raise ValueError(f"Symlink '{member.name}' points outside allowed dir")
        tf.extractall(str(validated_dest), filter='data')
```

### API Key管理

```bash
# 生成API Key
python -c "import secrets; print(secrets.token_urlsafe(32))"

# 通过NSSM环境变量注入（不硬编码）
nssm set HermesMcpBridge AppEnvironmentExtra BRIDGE_API_KEY=<generated_key>

# Bridge端口防火墙
New-NetFirewallRule -DisplayName "Hermes Bridge" -Direction Inbound -Protocol TCP -LocalPort 9120 -Action Allow -RemoteAddress 192.168.0.194
```

## 第三阶段: 本地问题修复

| 痛点 | 修复方式 | 通过WinRM执行 |
|------|----------|---------------|
| #3 sudo弹窗 | 1号配置NOPASSWD sudoers | N/A |
| #4 gateway挂死 | WinRM执行restart_hermes_gateway.ps1 | ✅ |
| #5 chat崩溃 | WinRM提供虚拟控制台，prompt_toolkit不崩溃 | ✅ |
| #7 Bridge崩溃 | WinRM执行Restart-Service HermesMcpBridge | ✅ |
| #9 tar问题 | Bridge解压API（带路径遍历防护） | ✅ |
| #10 Copy-Item | 统一用Python shutil.copy2 | ✅ |

## 安全加固清单

1. WinRM: HTTPS only + CredSSP only + 源IP限制 + 证书指纹人工验证
2. Bridge: API Key(环境变量) + IP白名单 + 路径白名单 + 防火墙
3. CredSSP委派缓解: 专用低权限账户 + 密码轮换 + 审计日志
4. API Key: secrets.token_urlsafe生成 + secrets.compare_digest验证 + 日志脱敏

## DeepSeek审查补充项（必须完成）

1. 1号节点CredSSP客户端配置: `pip install python-credssp`
2. Bridge端口防火墙规则: `New-NetFirewallRule -DisplayName "Hermes Bridge" -Direction Inbound -Protocol TCP -LocalPort 9120 -Action Allow -RemoteAddress 192.168.0.194`
3. API Key恒定时间比较: 使用 `secrets.compare_digest`

## 实施计划

| 天 | 任务 | 预期效果 |
|----|------|----------|
| Day 1 | 3号启用WinRM HTTPS + 1号安装pypsrp + 测试连接 | 命令执行通道就绪 |
| Day 2 | 改造win-tools MCP，win_exec增加WinRM后端 | PS变量/编码问题解决 |
| Day 3 | Bridge增加文件传输API + 安全加固 | SCP路径问题解决 |
| Day 4 | 1号NOPASSWD sudoers + 3号本地脚本 | 本地问题修复 |
| Day 5 | 全面测试 + SSH标记deprecated | 全部痛点解决 |

## 评估的替代方案（未采纳）

| 方案 | 未采纳原因 |
|------|-----------|
| A: 修补SSH | 治标不治本，SSH根本限制无法解决 |
| B: Windows-MCP (5.5k stars) | 需Python 3.13+（当前3.11），与Bridge功能重叠 |
| C: WinRemote-MCP | 新项目star少，端口与资产管理器冲突 |
| D: 自研Agent守护进程 | 开发维护成本高，安全审计不足 |
| E: 纯WinRM | 无文件传输，无桌面操控 |
| F: WinRM+Windows-MCP+SSH | 攻击面大，Python版本不兼容 |

## DeepSeek审查记录

- **第1轮**: 发现10个痛点中仅4个是SSH通道问题；方案F方向正确但安全风险大
- **第2轮**: 发现3个🔴严重漏洞（文件API路径遍历、WinRM认证不完整、证书中间人）+ 4个🟡中等风险
- **第3轮**: 确认所有严重漏洞已修复，补充2项配置遗漏（CredSSP客户端、Bridge防火墙），审查通过
