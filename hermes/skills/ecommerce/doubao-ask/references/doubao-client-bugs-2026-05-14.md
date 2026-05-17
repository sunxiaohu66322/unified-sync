# doubao_client.py Bug修复记录 2026-05-14

## Bug1: 命令行模式缺少connect()调用

### 现象
```bash
cd ~/doubao && python3 doubao_client.py "你好"
# 输出: None
# 日志: [发送] 未连接
```

### 根因
`doubao_client.py` 第585行（原版），命令行直接调用模式：
```python
prompt_text = " ".join(args.prompt)
result = client.send_and_wait(prompt_text)  # 没有先调connect()!
```

而 `ask()` 方法内部有完整的 connect→load_cookies→check_login→save_cookies 流程。

### 修复
在 `send_and_wait()` 之前添加：
```python
if not client.connect():
    print("[错误] 无法启动浏览器")
    sys.exit(1)
client.load_cookies()
client.check_login()
client.save_cookies()
```

## Bug2: textarea.type()长文本超时

### 现象
```bash
python3 doubao_client.py "以下是视频字幕（2094字符）..."
# 日志: [发送] 失败: ElementHandle.type: Timeout 30000ms exceeded.
```

### 根因
`textarea.type(prompt, delay=20)` 逐字输入，每字符20ms延迟。
- 2094字符 × 20ms = 41.88秒 > Playwright默认30秒超时

### 修复
```python
# 旧代码
textarea.fill("")  # 清空
textarea.type(prompt, delay=20)  # 逐字输入

# 新代码
textarea.fill(prompt)  # 一次性填充
time.sleep(0.3)
textarea.press("Enter")  # 发送
```

注意：`fill()` 没有逐字动画，豆包可能检测到非人类输入。但实测豆包不限制这种方式。

## Bug3: headless模式登录态丢失

### 现象
```
[启动] 初始化Playwright...
[启动] 启动失败: BrowserType.launch_persistent_context: Target page, context or browser has been closed
# 降级到headless
[启动] Chromium(headless)已启动
[启动] 页面就绪
[Cookie] 已加载 51 条Cookie
[登录] 检测结果: {'logged_in': False, 'reason': 'login_btn_visible', 'url': 'https://www.doubao.com/chat/'}
# 然后进入置顶窗口+提示音死循环
```

### 根因
1. GPU初始化失败导致GUI模式崩溃（VNC :1 + Chromium GPU冲突）
2. 降级到headless后，Cookie虽然在文件里（51条），但headless Chromium的Cookie存储隔离
3. 未登录状态下，代码进入"等待主人手动登录"循环，但headless没有窗口可看

### 临时方案
- 检测到headless降级时，直接跳过豆包，改用其他分析方式
- 或修复GPU问题让GUI模式正常启动

### GPU初始化失败的可能原因
- VNC虚拟显示不支持硬件加速
- Chromium的`--disable-gpu`参数可能不够，需要加`--disable-software-rasterizer`
- 或设置环境变量 `CHROMIUM_FLAGS="--disable-gpu --disable-software-rasterizer"`

## 豆包无法访问抖音链接

### 现象
```
豆包回复: "我无法直接访问、打开抖音外部链接"
```

### 确认
2026-05-14 实测：豆包网页版不能直接打开抖音视频链接。
即使传完整分享文案+链接，豆包也只做文字理解，无法播放视频。

### 正确方案
1. 下载视频（Windows download_video.py）
2. STT提取字幕（Linux faster_whisper）
3. 把字幕文本发给豆包分析
