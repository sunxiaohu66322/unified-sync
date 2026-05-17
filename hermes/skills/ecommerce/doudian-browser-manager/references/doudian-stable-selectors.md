# 抖店后台页面稳定selector参考（PW Recorder录制验证，2026-05-13）

## 商品管理页 (fxg.jinritemai.com/ffa/g/list)

### 稳定selector
- "全部"tab: `#rc-tabs-0-tab-all`
- "导出查询商品"按钮: `#exportSearchedGoods`
- "导出"确认按钮: 无稳定id，用 `page.get_by_role("button", name="导出")` 或文本定位

### 导出商品库操作序列（免登录版）
```python
# 前提：用launch_persistent_context加载User Data，无需登录
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=r"C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\shop_01\User Data",
        headless=False
    )
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    
    # 1. 直接导航到商品管理页（不需要从首页点菜单）
    page.goto("https://fxg.jinritemai.com/ffa/g/list")
    page.wait_for_load_state("networkidle")
    
    # 2. 点击"全部"tab
    page.click("#rc-tabs-0-tab-all")
    page.wait_for_load_state("networkidle")
    
    # 3. 点击"导出查询商品"
    page.click("#exportSearchedGoods")
    page.wait_for_timeout(1000)
    
    # 4. 点击"导出"确认（弹窗中的按钮）
    page.get_by_role("button", name="导出").click()
    
    ctx.close()
```

### PW Recorder录制发现的脆弱selector（不要用）
- 商品管理链接: `div:nth-of-type(1) > div > div:nth-of-type(5) > div:nth-of-type(4) > ...` → 直接用URL导航替代
- 协议checkbox: `div:nth-of-type(1) > div > div:nth-of-type(1) > div > ... > label > span > input` → 用 `input[type="checkbox"]`
- 登录按钮: `div:nth-of-type(1) > div > ... > section > div:nth-of-type(6) > button` → 用 `button.account-center-action-button`
- "邮箱登录"switch: nth-of-type链 → 用class selector `[class*="switch-switch"][class*="email"]`