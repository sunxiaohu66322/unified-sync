# 浏览器自动化反检测与多店铺管理 — 5轮DeepSeek审查完整记录

> 来源：浏览器操控优化方案 v4→v7.1，2026-05-07
> 场景：12个抖店（家具类目）的浏览器自动化，3号Windows工作站

## 一、审查历程摘要

| 轮次 | 版本 | 🔴致命 | 🟠高危 | 关键发现 |
|------|------|--------|--------|---------|
| 1 | v4 | 3 | 4 | Chrome user-data-dir锁死/Cookie损坏；手动登录缺远程通道；Web UI认证不足 |
| 2 | v5 | 4 | 4 | WebDriver检测（navigator.webdriver）；sessionStorage依赖未验证；保活覆盖损坏登录态；DPAPI无灾难恢复 |
| 3 | v6 | 1 | 3 | 反检测措施不足以规避抖店高级检测（指纹/CDP/行为/网络） |
| 4 | v7 | 2 | 3 | 行为随机化关键路径缺失（monkey-patch未强制执行）；Token暴力破解窗口 |
| 5 | v7.1 | 0 | 0 | ✅ 通过，残留中低危风险 |

## 二、核心漏洞模式（可复用于其他浏览器自动化项目）

### VULN: Chrome user-data-dir 进程锁死
- **根因**：Playwright `launchPersistentContext` + `userDataDir` 异常退出时残留 SingletonLock/SingletonSocket/SingletonCookie
- **修复**：改用 `storageState` 模式（只保存 cookies+localStorage，不依赖文件锁）
- **降级**：如果必须用 user-data-dir（如 sessionStorage 依赖），需要严格进程管理：清理锁文件 + 单实例互斥 + portalocker 文件锁

### VULN: WebDriver 检测
- **根因**：Playwright 默认暴露 `navigator.webdriver=true`
- **修复三层**：
  1. 启动参数：`--disable-blink-features=AutomationControlled` + `ignore_default_args=["--enable-automation"]`
  2. 注入脚本：`playwright-stealth`（覆盖 chrome.runtime、navigator.plugins 等）
  3. 行为模拟：AntiDetectPageWrapper monkey-patch（强制所有 click/type/scroll 经过随机延迟+偏移）
- **关键**：monkey-patch 必须硬断言验证（`assert page.click.__name__ == 'human_click'`），且新页面自动重 patch
- **使用真实 Chrome**：`channel='chrome'` 而非 Chromium

### VULN: 行为随机化关键路径缺失
- **根因**：定义了 human_click/human_type 函数但 browser-use 内部直接调用原始 Playwright API
- **修复**：monkey-patch Playwright 的 page.click、page.type、page.locator().click，确保所有路径经过随机化
- **教训**：反检测措施如果不在执行路径上强制生效，等于没有

### VULN: sessionStorage 依赖
- **根因**：`storageState` 只保存 cookies + localStorage，不包含 sessionStorage。如果抖店 token 存在 sessionStorage 中，恢复后登录态失效
- **修复**：必须实测先行（手动登录→导出→关闭→恢复→检查），不能假设
- **降级方案**：launchPersistentContext / CDP注入 / token refresh API

### VULN: 保活覆盖损坏登录态
- **根因**：保活脚本导出新 state 直接覆盖原文件，如果新 state 无效则唯一有效登录态丢失
- **修复**：事务性更新——导出到临时文件→独立context验证→成功才原子替换（os.replace）→保留最近3个历史版本

### VULN: DPAPI 灾难恢复
- **根因**：DPAPI 绑定 Windows 账户，系统重装后密钥丢失，无法解密
- **修复**：双保险——日常用 DPAPI，备份用 GPG 对称加密 scp 到 Linux 节点。GPG 密码存主人手机密码管理器

### VULN: Token 暴力破解
- **根因**：Bearer Token 如果用 uuid4() 或弱随机数，可被在线枚举
- **修复**：`secrets.token_urlsafe(32)`（256位熵）+ nginx 1r/s 速率限制 + fail2ban 5次401封禁15分钟

## 三、反检测纵深防御体系

```
Layer 1: 启动参数（隐藏自动化标志）
Layer 2: playwright-stealth（覆盖浏览器指纹特征）
Layer 3: AntiDetectPageWrapper monkey-patch（强制行为随机化）
Layer 4: 反检测监控（操作后检查异常，自动暂停降级）
Layer 5: 降级机制（Level 0-3，从自动化到完全手动）
```

### 行为随机化代码模板

```python
import random, time, asyncio

class AntiDetectPageWrapper:
    def __init__(self, page):
        self._page = page
    
    def activate(self):
        # Patch page.click
        self._page._original_click = self._page.click
        async def human_click(selector, **kwargs):
            await asyncio.sleep(random.uniform(0.3, 1.0))
            box = await self._page.locator(selector).bounding_box()
            if box:
                x = box['x'] + box['width'] * random.uniform(0.3, 0.7)
                y = box['y'] + box['height'] * random.uniform(0.3, 0.7)
                await self._page.mouse.click(x, y)
            else:
                await self._page._original_click(selector, **kwargs)
        self._page.click = human_click
        
        # Patch page.type
        self._page._original_type = self._page.type
        async def human_type(selector, text, **kwargs):
            for char in text:
                await self._page._original_type(selector, char, delay=random.randint(50, 150))
                await asyncio.sleep(random.uniform(0.02, 0.08))
        self._page.type = human_type
        
        # Patch locator().click
        original_locator = self._page.locator
        def patched_locator(selector):
            loc = original_locator(selector)
            loc._original_click = loc.click
            async def wrapped_click(**kwargs):
                await asyncio.sleep(random.uniform(0.2, 0.8))
                box = await loc.bounding_box()
                if box:
                    x = box['x'] + box['width'] * random.uniform(0.2, 0.8)
                    y = box['y'] + box['height'] * random.uniform(0.2, 0.8)
                    await self._page.mouse.click(x, y)
                else:
                    await loc._original_click(**kwargs)
            loc.click = wrapped_click
            return loc
        self._page.locator = patched_locator
        
        # 硬断言验证
        assert self._page.click.__name__ == 'human_click', "CRITICAL: Anti-detect patch failed!"
```

## 四、storageState 事务性保活模板

```python
def refresh_shop_state(shop_id, state_file):
    # 1. 加载当前有效 state（解密）
    current_state = decrypt_and_load(state_file)
    
    # 2. 启动浏览器，恢复 state
    context = browser.new_context(storage_state=current_state)
    page = context.new_page()
    stealth_sync(page)
    
    # 3. 访问抖店
    page.goto("https://fxg.jinritemai.com/")
    page.wait_for_load_state("networkidle")
    
    # 4. 多维度验证
    is_valid, reason = validate_storage_state(page)
    if not is_valid:
        mark_expired(shop_id)
        notify_owner(shop_id, f"Cookie invalid: {reason}")
        context.close()
        return False
    
    # 5. 导出新 state 到临时文件
    new_state = context.storage_state()
    temp_file = state_file + ".tmp"
    encrypt_and_save(new_state, temp_file)
    
    # 6. 验证新 state（独立 context）
    verify_state = decrypt_and_load(temp_file)
    verify_context = browser.new_context(storage_state=verify_state)
    verify_page = verify_context.new_page()
    stealth_sync(verify_page)
    verify_page.goto("https://fxg.jinritemai.com/")
    verify_page.wait_for_load_state("networkidle")
    verified, _ = validate_storage_state(verify_page)
    verify_context.close()
    
    if verified:
        rotate_versions(state_file, keep=3)  # 保留最近3个历史版本
        os.replace(temp_file, state_file)    # 原子替换
        context.close()
        return True
    else:
        os.remove(temp_file)  # 新 state 无效，删除临时文件
        context.close()
        return False

def validate_storage_state(page):
    """多维度验证：登录态 + 风控标志 + 数据可见性"""
    content = page.content()
    if '请登录' in content or '登录失效' in content:
        return False, "not_logged_in"
    risk_indicators = ['data-captcha-challenge', 'browser-is-automated', '__sec_info']
    for indicator in risk_indicators:
        if indicator in content:
            return False, f"risk_flag: {indicator}"
    if '订单' not in content and 'order' not in content.lower():
        return False, "critical_data_hidden"
    return True, "valid"
```

## 五、降级机制设计

| 级别 | 触发条件 | 操作方式 | 技术实现 |
|------|---------|---------|---------|
| Level 0 | 正常 | browser-use 完整自动化 | CDP + 行为随机化 + monkey-patch |
| Level 1 | 触发验证码/风控 | 暂停自动化，RDP手动 | 暂停+Telegram通知+120s超时 |
| Level 2 | 频发风控 | 抖店开放平台API | OAuth2.0 Token，脱离浏览器 |
| Level 3 | API也受限 | 完全手动 | RDP远程操作 |

**Level 2 关键**：必须提前为所有店铺申请 OAuth Token（每店一次扫码授权），否则降级时无 API 可用。

## 六、DeepSeek 审查中的关键洞察

1. **修复可能引入新漏洞**：v4修复Docker问题→v5暴露Chrome扩展供应链攻击；v5修复Cookie损坏→v6暴露反检测不足。每轮修复后必须重新审视整体攻击面。

2. **"有条件通过"是常见中间态**：DeepSeek给出"⚠️ 有条件通过"时，说明方案骨架已健壮，只需修复列出的具体项。不要重写整个方案，只修指定项。

3. **抖店后台 vs 消费者端的检测强度差异**：商家后台（fxg.jinritemai.com）对自动化容忍度远高于消费者端。大量ERP工具（店透视、蝉妈妈）通过浏览器自动化操作商家后台。但CDP注入与OAuth API调用有本质区别，平台可以区分。

4. **反检测的核心教训**：定义反检测函数≠反检测生效。必须在执行路径上强制拦截（monkey-patch），否则AI/LLM生成的代码会绕过wrapper直接调用原始API。

5. **保活验证不能只看HTTP 200**：需要多维度验证（登录态+风控标志+数据可见性），否则可能"静默降权"——Cookie被接受但返回模糊数据。

## 七、用户约束（本次会话确认）

- 不需要 AdsPower 指纹浏览器
- 不需要住宅代理（访问国内网站）
- 核心需求：12个店铺的账号/Cookie 管理 + 浏览器操控稳定性
- 成本目标：$0/月（全部免费开源）
