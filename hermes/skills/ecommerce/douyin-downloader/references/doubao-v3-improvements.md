# 豆包v3改进与抖音链接访问问题

## 会话：2026-05-12

## 核心发现：豆包不能直接访问抖音链接

### 测试结果

| 方法 | 结果 | 说明 |
|------|------|------|
| 豆包+抖音短链接 | ❌ 返回"非公开视频，无法访问" | 豆包联网功能无法解析v.douyin.com短链接 |
| 豆包+抖音短链接(第一次测试) | ⚠️ 返回错误视频内容 | 豆包猜测了另一个视频的内容 |
| 豆包+关键词搜索prompt | ✅ 返回正确内容 | 从分享文本提取标题+标签，让豆包搜索 |
| Playwright+抖音页面(headless) | ❌ 验证码中间页 | 抖音反爬检测 |
| requests+抖音页面HTML | ❌ 返回183字节 | 反爬JS脚本 |
| requests+aweme/detail API(无签名) | ❌ 未测试 | 需要a_bogus签名 |

### 正确流程

```
主人分享文本 → 提取标题+标签 → 构造搜索prompt → 豆包联网搜索 → 返回结果
```

### 分享文本解析

主人发的抖音分享格式：
```
9.76 :6pm D@U.yt caN:/ 01/28 Claude Code命令大全 #claudecode #ai编程 #ai技术 #经验分享  https://v.douyin.com/rY_S1BxYmZw/ 复制此链接，打开Dou音搜索，直接观看视频！
```

提取规则：
- 标题：去掉数字前缀(`9.76`)、标签(`#xxx`)、链接、尾部提示语
- 标签：`#`开头的词
- 链接：`https://v.douyin.com/xxx/`

## doubao_lite_v3.py 改进

### vs v2 (doubao_lite.py) 的关键差异

| 项目 | v2 | v3 |
|------|----|----|
| prompt发送 | `chat(url, prompt)` 拼接URL到prompt | `chat(prompt)` 直接发送用户prompt |
| 完成检测 | 只检测action bar按钮(>=6) | 按钮检测 + 文本长度稳定5次(>50字符) |
| 超时 | 60秒 | 180秒（搜索类回复更慢） |
| Cookie保存 | 无 | `save_cookies()` 每次登录后自动保存 |
| 结果输出 | print到stdout | 保存到`doubao_result.txt`文件 |
| 编码问题 | GBK print报错 | 文件保存避免编码问题 |

### wait_reply 改进逻辑

```python
# v2: 只看按钮
if btn_count >= 6:
    return True

# v3: 按钮 + 文本稳定
if btn_count >= 6:
    return True
if msg_len > 0 and msg_len == last_len:
    stable_count += 1
    if stable_count >= 5 and msg_len > 50:
        return True  # 文本长度5次不变，视为完成
```

### doubao_ask.py 用法

```bash
# 从Linux SSH到Windows执行
ssh Administrator@192.168.0.107 "cmd /c \"cd /d D:\\SimonApp\\douyin-downloader && python doubao_ask.py '搜索prompt'\""

# 结果保存到
D:\SimonApp\douyin-downloader\doubao_result.txt

# 读取结果（base64绕过编码问题）
ssh Administrator@192.168.0.107 "powershell -Command \"[Convert]::ToBase64String([IO.File]::ReadAllBytes('D:\\SimonApp\\douyin-downloader\\doubao_result.txt'))\"" | base64 -d
```

## SSH编码陷阱汇总

Windows SSH返回中文时，以下方式会失败：
- 直接SSH执行Python → `'utf-8' codec can't decode byte 0xcb`
- PowerShell `Get-Content` → 同上
- MCP win_tools → WinRM失败 + SSH fallback编码错误

**可靠方案**：
1. 写.py脚本到Windows（`cat << 'PYEOF' | ssh ... "cat > path"`），脚本内`sys.stdout.reconfigure(encoding='utf-8')`
2. `cmd /c "python script.py"` — cmd管道输出中文正常
3. PowerShell base64编码 → Linux端 `base64 -d` 解码
4. 结果保存到文件 → base64读取

## 文件清单

| 文件 | 路径 | 用途 |
|------|------|------|
| doubao_lite_v3.py | D:\SimonApp\douyin-downloader\ | v3核心客户端（推荐） |
| doubao_ask.py | D:\SimonApp\douyin-downloader\ | 封装入口，结果保存到文件 |
| doubao_result.txt | D:\SimonApp\douyin-downloader\ | 最近一次豆包回复结果 |
| doubao_lite.py | D:\SimonApp\douyin-downloader\ | v2旧版（仍可用） |
| ask_doubao.py | D:\SimonApp\douyin-downloader\ | v2封装（URL拼接方式，不推荐） |
| douyin_extract.py | D:\SimonApp\douyin-downloader\ | Playwright提取视频信息（被验证码拦截，不可用） |
| fetch_video_info.py | D:\SimonApp\douyin-downloader\ | requests提取视频信息（被反爬，不可用） |
