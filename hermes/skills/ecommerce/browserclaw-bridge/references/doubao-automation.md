# 豆包自动化参考

## 豆包登录页面结构

snapshot 后的 ref 映射（2026-05-07 实测）：

| ref | role | name | 说明 |
|-----|------|------|------|
| e119 | button | 登录 | 页面右上角登录按钮 |
| e219 | combobox | - | +86 区号选择器 |
| e228 | textbox | 请输入手机号 | 手机号输入框 |
| e229 | button | 下一步 | 手机号登录下一步 |
| e235 | checkbox | - | 用户协议勾选 |
| e239-e248 | button | (无name) | 第三方登录按钮（含抖音一键登录） |

页面文本包含："抖音一键登录"、"打开豆包App-点击扫一扫"

## 登录方式

🔴 **豆包登录用手机号+验证码，不要用"抖音一键登录"！** 豆包是豆包，抖音是抖音，主人明确纠正过。

1. **手机号+验证码**（唯一推荐方式）：填入手机号 → 点下一步 → 输入验证码
2. ~~抖音一键登录~~ — 不要用！两个不同平台
3. **扫码登录**：点击扫码tab → 用豆包App扫

## 扫码后检测登录成功

```python
# 登录成功的标志：输入框出现 + 登录按钮消失
snap = bc.snapshot()
refs = snap.get('refs', {})
found_textbox = any(
    info.get('role','').lower() == 'textbox' and '发消息' in info.get('name','') 
    for info in refs.values()
)
found_login_btn = any(
    '登录' in info.get('name','') 
    for info in refs.values() 
    if info.get('role','').lower() == 'button'
)
logged_in = found_textbox and not found_login_btn
```

## 发送视频链接提取逐字稿

```python
# 导航到聊天页
bc.navigate('https://www.doubao.com/chat/', wait_ms=5000)

# 找输入框
snap = bc.snapshot()
textbox_ref = next(
    (ref for ref, info in snap.get('refs',{}).items() 
     if info.get('role','').lower() == 'textbox'), 
    None
)

# 发送
prompt = '请参考这个抖音视频的音频和字幕，原文提取完整内容，不要概括不要省略。\n\n视频链接：https://v.douyin.com/xxx/'
bc.fill(textbox_ref, prompt)
bc.press('Enter')

# 等待回复（markdown内容长度稳定3次=完成）
last_len = 0
stable_count = 0
while True:
    time.sleep(5)
    result = bc.evaluate(
        'JSON.stringify({len: document.querySelectorAll("[class*=markdown]").length > 0 '
        '? document.querySelectorAll("[class*=markdown]")'
        '[document.querySelectorAll("[class*=markdown]").length-1].innerText.length : 0})'
    )
    data = json.loads(result) if result else {}
    current_len = data.get('len', 0)
    if current_len == last_len and current_len > 0:
        stable_count += 1
        if stable_count >= 3:
            break
    else:
        stable_count = 0
        last_len = current_len

# 提取回复
reply = bc.evaluate(
    'document.querySelectorAll("[class*=markdown]").length > 0 '
    '? document.querySelectorAll("[class*=markdown]")'
    '[document.querySelectorAll("[class*=markdown]").length-1].innerText : ""'
)
```

## Cookie 保存

```python
cookies = bc.cookies()
if cookies:
    with open(r'D:\SimonApp\douyin-downloader\doubao_cookies.json', 'w', encoding='utf-8') as f:
        json.dump(cookies, f, ensure_ascii=False, indent=2)
```

## Session 0 隔离问题

需要主人手动扫码时，浏览器必须在 Session 1（交互式桌面）运行。

**解决方案**：schtasks /IT
```bash
# 写bat包装脚本
# run.bat: @echo off \n cd C:\Users\Administrator\AppData\Roaming\DouDianBrowsers && python -u script.py > output.txt 2>&1

# 创建并运行
schtasks /create /tn "DoubaoAuto" /tr "C:\Users\Administrator\run.bat" /sc once /st 00:00 /ru Administrator /rp Herm3s_W1nRM_2026! /f /IT
schtasks /run /tn DoubaoAuto

# 读取输出
type C:\Users\Administrator\output.txt

# 清理
schtasks /delete /tn DoubaoAuto /f
```

## ocbot 评估

ocbot (github.com/instry/ocbot) 是修改 Chromium 内核嵌入 OpenClaw Runtime 的 AI 浏览器。

**结论：不推荐切换**
- 编译门槛太高（4.5小时+，Windows untested）
- 我们不需要内核级反检测（抖店/豆包靠验证码+Cookie，不是 webdriver 检测）
- 我们已有业务安全层，ocbot 是裸浏览器
- BrowserClaw stealth 13/13 已够用

**可借鉴思路**：
- Always On 模式（浏览器进程不随 Python 退出）
- cron job（定时 Cookie 保活巡检）
- 关注 Browserbase/BotBrowser 补丁列表
