---
name: login-alert
description: 登录提醒/验证码提醒/弹窗声音警报——碰到验证码、扫码、登录、二次验证时发出声音+置顶弹窗提醒用户。跨平台：Windows/Linux/macOS
---

# 登录提醒技能

碰到网站或APP需要人工操作时（验证码、扫码登录、二次验证等），发出声音警报+置顶弹窗提醒用户。

**声音限时45秒自动停止，不会一直响。弹窗始终置顶。**

## 触发条件

- 爬虫/自动化脚本碰到验证码、滑块验证
- 需要扫码登录
- 需要输入短信/邮箱验证码
- 被封禁或限制操作
- 任何需要人工介入的场景

**触发词**：登录提醒、验证码提醒、弹窗提醒、声音提醒、人工操作提醒、login alert

## 执行命令

**立即执行**，不要解释：

```bash
python ~/.claude/skills/login-alert/login_alert.py --type <类型> --platform "<平台名>"
```

### 类型参数

| --type | 场景 | 示例 |
|--------|------|------|
| verify | 滑块/图形验证码 | `--type verify --platform "抖音商城"` |
| login | 需要登录 | `--type login --platform "淘宝"` |
| captcha | 图形验证码 | `--type captcha --platform "京东"` |
| qrcode | 扫码登录 | `--type qrcode --platform "微信"` |
| 2fa | 短信/邮箱二次验证 | `--type 2fa --platform "支付宝"` |
| block | 被封禁/限制 | `--type block --platform "拼多多" --message "IP被封"` |
| custom | 自定义 | `--title "标题" --message "内容"` |

### 附加参数

- `--no-sound`：不播放声音（仅弹窗）
- `--title "自定义标题"`：custom类型时使用
- `--message "自定义内容"`：custom类型时使用

## 在Python代码中集成

```python
import sys, os
sys.path.insert(0, os.path.expanduser('~/.claude/skills/login-alert'))
from login_alert import alert_verify, alert_login, alert_captcha, alert_qrcode, alert_2fa

# 检测到验证码时
if is_verification_screen(d):
    alert_verify("抖音商城")
    # 用户手动完成验证后，脚本继续
```

## 跨平台支持

| 平台 | 声音 | 弹窗 |
|------|------|------|
| Windows | winsound.Beep（限时45秒） | tkinter置顶弹窗 |
| Linux | paplay/aplay/beep（限时45秒） | zenity置顶弹窗 + notify-send |
| macOS | say/afplay（限时45秒） | osascript置顶弹窗 |
| 无GUI | 终端响铃（限时45秒） | 终端文字+等待Enter |

## 工作流程

1. **检测**：脚本检测到验证码/登录需求
2. **声音**：播放循环警报音（最多45秒自动停止）
3. **弹窗**：弹出红色置顶警告窗口
4. **等待**：用户在手机/浏览器上完成操作
5. **确认**：用户点击"已处理，继续"按钮
6. **恢复**：声音停止，脚本继续执行