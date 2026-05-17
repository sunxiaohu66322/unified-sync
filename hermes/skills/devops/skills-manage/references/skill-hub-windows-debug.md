# skill-hub Windows远程调试笔记

## 2026-05-09 验证结果

### skill-hub在Windows 3号的运行状态

| 检查项 | 结果 |
|--------|------|
| node.exe进程 | ✅ 运行中，PID 25216，内存~80MB |
| 端口3456监听 | ✅ TCP 127.0.0.1:3456 LISTENING |
| 磁盘skills数量 | hermes 26 + openclaw 10 + claude 24 + agents 11 |

### 关键发现（2026-05-09 已修复 → 不再需要SSH隧道）

**已修复**：`dist/server/index.js` 中 `host: '127.0.0.1'` 已改为 `host: '0.0.0.0'`，可直接从外部访问 `http://192.168.0.107:3456`。

原始问题：skill-hub只监听127.0.0.1，需SSH隧道才能从Linux访问Windows。
修复后：直接 `curl http://192.168.0.107:3456` 即可，无需隧道。

### SSH到Windows的稳定性问题

SSH连接到Windows 3号**非常不稳定**，经常超时（15-30秒也不够）。`start /b` 在SSH内联执行时行为也不可靠。

**稳定的Windows远程操作方式**：
```bash
# 用SSH执行PowerShell脚本文件（不是内联命令）
ssh administrator@192.168.0.107 "powershell -File C:\\path\\to\\script.ps1"

# 或者用here-string避免转义问题
ssh administrator@192.168.0.107 'powershell -Command "具体命令"'
```

**不稳定的方式**（经常超时）：
- 多行PowerShell命令通过SSH内联执行
- SSH后立即执行需要交互的命令
- 涉及网络诊断（netstat, Get-NetTCPConnection等）的命令

### 从Linux SSH隧道测试Windows skill-hub API

```python
import subprocess, time, json

# 建立SSH隧道
proc = subprocess.Popen(
    ['ssh', '-f', '-N', '-L', '3456:127.0.0.1:3456', 'administrator@192.168.0.107'],
    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
)
time.sleep(3)

# 测试API
r = subprocess.run(['curl', '-s', '--connect-timeout', '5', 'http://127.0.0.1:3456/api/skills'],
                  capture_output=True, text=True, timeout=10)
data = json.loads(r.stdout)
print(f"Total: {data.get('total')}")

proc.terminate()
```

### Windows端skill-hub启动方式

```powershell
# 方式1：直接启动（推荐，会话0不显示输出）
Start-Process 'D:\Users\Administrator\AppData\Roaming\npm\skill-hub.cmd' -NoNewWindow -PassThru

# 方式2：start命令后台运行（输出到文件）
start /b D:\Users\Administrator\AppData\Roaming\npm\skill-hub.cmd > C:\Users\Administrator\skill-hub-out.txt 2>&1

# 验证端口
netstat -ano | findstr ":3456"
```

### skills-manage vs skill-hub选型

| 场景 | 推荐 | 原因 |
|------|------|------|
| Windows Server（3号） | **skill-hub** | Tauri需要桌面组件，Server无GUI |
| Linux无头服务器 | **skill-hub** | 同样无GUI，Tauri跑不了 |
| 需要图形界面管理 | skills-manage | Tauri桌面应用，视觉效果好 |
| 快速CLI管理 | skill-hub | 启动快，API清晰 |

### 下次操作建议

如果需要再次检查Windows skill-hub状态，不需要SSH隧道慢慢折腾。直接在Windows上操作更快：
```powershell
# 检查是否运行
netstat -ano | findstr ":3456"

# 查看进程
tasklist /fi "imagename eq node.exe"

# 重启skill-hub
taskkill /PID 25216 /F
start /b D:\Users\Administrator\AppData\Roaming\npm\skill-hub.cmd
```
