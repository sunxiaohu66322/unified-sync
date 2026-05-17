# doubao_client.py Bug修复记录 2026-05-14 (第二轮)

## Bug3: snap Chromium在Playwright下崩溃（替换Bug3旧版"headless登录态丢失"）

### 现象
```
[Chromium persistent] 启动成功, pages=1
[测试导航] 成功: https://www.doubao.com/chat/
[登录] 检测异常: Target page, context or browser has been closed
```

### 根因
snap Chromium (`/snap/chromium/`) 与Playwright不兼容：
1. **`connect_over_cdp`方案**：CDP接口`http://localhost:9222/json`返回正确的doubao.com URL，但Playwright的`connect_over_cdp()`连接后，`context.pages[0].url`变成`chrome-error://chromewebdata/`——CDP协议版本不匹配
2. **`launch_persistent_context`方案**：Chromium启动后几秒内GPU进程崩溃，页面变成`Target page, context or browser has been closed`

### 调试过程
- 手动用`execute_code`跑Python（Popen + CDP polling + connect_over_cdp）→ **成功**
- 同样代码通过`python3 doubao_client.py`调用 → **失败**
- 手动用`launch_persistent_context` + snap Chromium → **成功但几秒后崩溃**
- 换成Google Chrome → **完全稳定**

### 修复
```python
# 旧代码（snap Chromium）
executable_path=None  # 使用Playwright自带Chromium或系统默认

# 新代码（Google Chrome）
executable_path="/usr/bin/google-chrome-stable"
```

Google Chrome路径：`/usr/bin/google-chrome-stable` 或 `/opt/google/chrome/chrome`

## Bug4: 系统代理导致ERR_PROXY_CONNECTION_FAILED

### 现象
```
[测试导航] 失败: chrome-error://chromewebdata/
# 页面显示: ERR_PROXY_CONNECTION_FAILED
```

### 根因
系统环境变量设置了代理：
```
HTTP_PROXY=http://127.0.0.1:7890
HTTPS_PROXY=http://127.0.0.1:7890
```
但7890端口没有代理服务运行。Google Chrome启动时读取了这些环境变量，尝试通过不可用的代理连接。

**关键差异**：`execute_code`环境没有这些变量（Hermes进程未继承），但`terminal()`的shell环境有。这就是为什么手动测试成功但CLI模式失败。

### 修复
```python
# Python代码中清除代理
os.environ.pop('HTTP_PROXY', None)
os.environ.pop('HTTPS_PROXY', None)
os.environ.pop('http_proxy', None)
os.environ.pop('https_proxy', None)

# Chrome启动参数也加
args=[..., "--no-proxy-server"]
```

Shell调用时：
```bash
unset HTTP_PROXY HTTPS_PROXY http_proxy https_proxy && python3 doubao_client.py "问题"
```

## Bug5: SingletonLock阻止新Chrome实例

### 现象
Chrome启动后立即退出，日志无报错，但`ps aux`看不到Chrome进程。

### 根因
旧Chrome崩溃后留下锁文件：
```
~/doubao/doubao_pw_profile/SingletonLock
~/doubao/doubao_pw_profile/SingletonSocket
~/doubao/doubao_pw_profile/SingletonCookie
```
新Chrome实例检测到锁文件，认为profile已被占用，拒绝启动。

### 修复
```python
import pathlib
for lock_name in ["SingletonLock", "SingletonSocket", "SingletonCookie"]:
    lock_file = pathlib.Path(f"/home/simon/doubao/doubao_pw_profile/{lock_name}")
    if lock_file.exists():
        lock_file.unlink()
```

## Bug6: Cookie存在但未自动登录

### 现象
- 页面显示"登录"按钮（header处）
- 页面显示"已达使用上限，请登录以解锁该限制"
- Cookie文件有51条，`add_cookies()`也成功了
- 但页面只有10条Cookie，登录态未生效

### 根因
Cookie存在于浏览器中，但页面加载时没有自动应用登录态。需要点击"登录"按钮触发Cookie应用。

### 修复
```python
# check_login()中检测"已达使用上限"
has_limit = page.evaluate('() => document.body.innerText.includes("已达使用上限")')
if has_limit:
    # 点击登录按钮触发Cookie应用
    page.evaluate("""
        () => {
            var btns = document.querySelectorAll('button');
            for (var btn of btns) {
                if ((btn.innerText || '').includes('登录')) {
                    btn.click();
                    return true;
                }
            }
            return false;
        }
    """)
    time.sleep(3)
```

## 调试方法论总结

### "手动测试成功但代码调用失败"的排查思路
1. **环境变量差异**：`execute_code` vs `terminal()` 的环境变量不同（代理、PATH等）
2. **进程残留**：旧进程的锁文件、端口占用
3. **浏览器引擎差异**：snap Chromium vs Google Chrome vs Playwright自带Chromium
4. **时序问题**：`connect_over_cdp`后页面可能还没加载完
5. **鲁班修改引入Bug**：缩进错误、语法错误、逻辑错误——每次鲁班修改后必须`ast.parse()`验证

### 关键调试命令
```bash
# 检查Chrome进程
ps aux | grep -E "doubao_pw|google-chrome" | grep -v grep

# 检查代理环境变量
echo "HTTP_PROXY=$HTTP_PROXY"

# 检查SingletonLock
ls ~/doubao/doubao_pw_profile/Singleton*

# Python语法验证
python3 -c "import ast; ast.parse(open('doubao_client.py').read()); print('OK')"

# 查看Chrome命令行参数
cat /proc/$(pgrep -f "doubao_pw_profile.*type=browser" | head -1)/cmdline | tr '\0' ' '
```
