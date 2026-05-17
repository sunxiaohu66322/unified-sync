---
name: "windows-vision"
description: "跨节点图片读取与视觉分析——自动处理Windows路径识别、文件传输、工具选择。将14步手动流程优化为1-2步自动完成。"
---

# Windows Vision — 跨节点图片读取

## 触发条件
- 用户提到Windows截图/图片路径（如 `G:\xxx.png`, `C:\Users\xxx.jpg`）
- 用户要求看/分析/读取远程(Windows)机器上的图片
- 用户提供图片路径且路径匹配Windows格式
- 用户说"看看3号节点上的截图"、"分析Windows上的图片"等

## ⚠️ 工具优先级（血的教训）

**本session的致命错误**：没有优先用 `mcp_minimax_understand_image`，绕了7步才成功。

`mcp_minimax_understand_image` 是 Minimax 的 MCP 图片理解工具，支持 HTTP URL 和本地文件，**最稳定**。`vision_analyze` 不稳定，不应作为首选。

```
工具选择顺序：
1. mcp_minimax_understand_image  ← 永远首选
2. vision_analyze               ← 降级备选（有时无响应）
3. MCP bridge + PowerShell      ← 最后降级（MCP易断连）
```

## 路径识别规则

```python
import re
WINDOWS_PATH_PATTERN = re.compile(r'^[a-zA-Z]:[\\/]')

def is_windows_path(path: str) -> bool:
    """严格判断是否为Windows路径：必须以盘符+冒号+斜杠开头"""
    return bool(WINDOWS_PATH_PATTERN.match(path.strip()))
```

注意：Linux路径如 `/home/Users/` 不会误判（不以盘符开头）。

## 标准流程

### 步骤1: 路径识别
- 检测路径是否为Windows路径
- 如果是Windows路径 → 进入跨节点流程
- 如果是Linux本地路径 → 直接用 `mcp_minimax_understand_image`（不走HTTP）

### 步骤2: 尝试HTTP URL直接访问（最快，1步）
```python
from urllib.parse import quote
# 将Windows路径转为URL安全格式
url_path = quote(windows_path.replace('\\', '/'), safe='/:@')
url = f"http://192.168.0.107:8091/img/{url_path}"
# 如果设置了token，优先用Header传递
# mcp_minimax_understand_image(image_source=url, prompt="用户的问题")
```

- 如果返回正常分析结果 → 完成
- 如果连接失败/403/404 → 降级到步骤3

### 步骤3: SCP拉取到本地（降级，2步）

**⚠️ 安全要求：必须使用subprocess列表形式，禁止shell拼接！**

正确实现：
```python
import subprocess, sys
script_path = os.path.expanduser("~/.hermes/skills/devops/windows-vision/scripts/windows_screenshot_pull.py")
result = subprocess.run(
    [sys.executable, script_path, windows_path],
    capture_output=True, text=True, timeout=60
)
local_path = result.stdout.strip()
```

**绝对禁止以下方式**：
- `os.system(f'python3 script "{path}"')` → 命令注入！
- `subprocess.run(f'python3 script "{path}"', shell=True)` → 命令注入！
- 任何将用户输入拼入shell命令字符串的方式

### 步骤4: 视觉分析
```python
# 首选（最稳定）
mcp_minimax_understand_image(image_source=local_path, prompt="用户的问题")

# 降级备选
vision_analyze(image_url=local_path, question="用户的问题")
```

**工具优先级**：
1. `mcp_minimax_understand_image` — 首选，最稳定
2. `vision_analyze` — 降级备选（有时无响应）

### 步骤5: 结果返回

## 环境依赖

- Windows 3号节点：192.168.0.107
- SSH密钥：~/.ssh/id_ed25519_simon
- HTTP图片服务：http://192.168.0.107:8091（NSSM服务，端口8091）
- 1号iptables：需放行8091端口
- Python依赖：Flask（Windows端HTTP服务）

## 陷阱与注意事项（持续更新）

### 🔴 致命错误：不要绕路
- **本session教训**：没用 `mcp_minimax_understand_image` 做首选，绕了7步才成功
- `vision_analyze` 对Windows路径支持差，不稳定，不要首选
- MCP bridge 容易断连，不要依赖
- 永远先用 `mcp_minimax_understand_image` 测试

### Windows部署关键细节
- **SSH+Windows cmd编码**：Windows cmd输出是GBK编码，`subprocess.run(..., encoding='gbk', errors='replace')` 才能正确解码
- **NSSM路径**：不在 `C:\nssm\` 而在 `C:\ProgramData\chocolatey\bin\nssm.exe`
- **HTTP服务验证**：部署后用 `curl -s http://127.0.0.1:8091/health` 确认服务正常
- **Flask已安装**：Windows 3号节点 `C:\Python311\python.exe` 已有Flask 3.1.3

### MCP Bridge断连时的降级
- MCP bridge断连时，Windows命令通道完全失效
- SSH是唯一可靠的降级通道，不依赖MCP
- `windows_screenshot_pull.py` 脚本完全通过SSH执行，不依赖MCP工具

### HTTP URL构建
```python
from urllib.parse import quote
# 将Windows路径转为URL安全格式：反斜杠→正斜杠，特殊字符编码
url_path = quote(win_path.replace('\\', '/'), safe='/:@')
url = f"http://192.168.0.107:8091/img/{url_path}"
```

### Token认证
- 环境变量 `HERMES_IMG_TOKEN`
- 优先用 `X-Auth-Token` Header传递（URL参数会被日志记录）
- 如果未设置token，Flask服务跳过认证（仅限内网）

### SCP安全
- 脚本内部使用 `-T` 选项（禁用伪终端）
- 使用 `--` 分隔符防止路径被解析为选项
- 临时文件用UUID命名，权限0o700
- 路径验证拒绝shell元字符和以`-`开头的basename

## DeepSeek审查记录

本方案经DeepSeek v4-pro四轮对抗审查：
- v1: 发现2个🔴（命令注入）、2个🟠（白名单过宽、Flask调试模式）
- v2: 修复PowerShell注入，但SCP遗漏-T选项 → 发现2个🔴（SCP注入）
- v3: 修复SCP -T + UUID文件名，但白名单startswith绕过 → 发现2个🔴（前缀匹配、Skill调用注入）
- v4: 修复白名单分隔符 + subprocess列表调用 → ✅ 审查通过，零🔴漏洞

详细记录：`~/.hermes/skills/ai/deepseek-adversary/references/windows-vision-review.md`
