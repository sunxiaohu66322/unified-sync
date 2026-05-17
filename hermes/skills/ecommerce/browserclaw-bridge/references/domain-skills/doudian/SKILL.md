# 抖店 Domain Skill
# BrowserClaw 操作抖店后台的站点专用知识

## 登录页 (fxg.jinritemai.com/login/common)

### 页面结构
- 默认手机验证码模式，必须切换到邮箱登录
- 邮箱switch: `<div class="account-center-switch-button switch-switch false email">` — 无ARIA role，snapshot看不到
- 邮箱输入框: `input[placeholder*="邮箱"]`
- 密码输入框: `input[type="password"]`
- 协议checkbox: `input[type="checkbox"]` — 不勾选则登录按钮disabled
- 登录按钮: `button.account-center-action-button`

### 操作序列
```python
# 1. 切换邮箱登录（snapshot盲区，必须用CDP直连）
# ❌ bc.click_by_text('邮箱登录') — BrowserClaw无此action，报Unknown action
# ✅ CDP Runtime.evaluate直连点击（唯一可靠方式）
cdp.eval("""(function() {
    var all = document.querySelectorAll('div');
    for (var i = 0; i < all.length; i++) {
        if (all[i].textContent.trim() === '邮箱登录' && all[i].children.length === 0) {
            all[i].click();
            return 'clicked';
        }
    }
    return 'not found';
})()""")
# 或坐标点击: bc.click_at_xy(640, 420)  # 大约位置，需根据实际截图调整

# 2. 填写邮箱密码（用fill_input确保React受控组件更新）
bc.fill_input('input[placeholder*="邮箱"]', 'sundoudianqijian01@163.com')
bc.fill_input('input[type="password"]', 'Yxh6557259')

# 3. 勾选协议
bc.click_by_role('checkbox')

# 4. 点击登录
bc.click_by_text('登录')

# 5. GeeTest验证码 — iframe内，坐标点击穿透
# 截图→Vision AI识别滑块位置→drag拖拽
shot = bc.screenshot_to_file()
# 外部: vision_analyze(shot['path'], '找到GeeTest滑块拼图和拖拽按钮的坐标')
# bc.drag(start_x, start_y, end_x, end_y, steps=15)
```

### 企业选择页
- 两个卡片: `[class*="index_roleItem"]`
- 必须点击第一个（抖店工作台），不能点第二个（企业工作台）
- 点击后跳转到: `https://fxg.jinritemai.com/ffa/mshop/homepage/index`

## 小猪管理器 (xiaozhu.huanhou.cn)

### 12个店铺shopId
| # | 店铺名 | shopId |
|---|--------|--------|
| 1 | 江西乐群云家居有限公司专卖店 | 188218891 |
| 2 | 江西乐群家居旗舰店 | 272229118 |
| 3 | 江西乐群业家居旗舰店 | 259936672 |
| 4 | 福建诚发电子商务有限公司专卖店 | 241226187 |
| 5 | 江西志诚发家居专卖店 | 241927354 |
| 6 | 乐群家居旗舰店 | 259982822 |
| 7 | 元乐群云家居专卖店 | 233924096 |
| 8 | 江西乐群云家居有限公司368专卖店 | 229615864 |
| 9 | 江西乐诚发家居专卖店 | 229607299 |
| 10 | 乐群商贸店 | 216391341 |
| 11 | CAIDAY KESHY商贸家居专卖店 | 16117273 |

### 功能URL
- 商品搬家: `/c/shopCopy/newShoplist`
- 抓搬: `/c/shopCopy/localItemList/{shopId}?count=10`
- 商品同步: `/c/shopCopy/tongbu/{shopId}?count=10`
- 违规自动删除: `/c/batchDelItem/manage?miniType=2`
- 批量删除/下架/修改: `/c/combainSearch/index`

### 授权页
- URL: `https://fuwu.jinritemai.com/authorize?service_id=21236&loginType=1`
- 必须先勾选checkbox: `input.auxo-checkbox-input`
- 然后点确认授权: `button.okButton--as2q6`

## 账号信息
- 9个邮箱账号: sundoudianqijian01~09@163.com
- 密码: Yxh6557259
- Cookie约3天过期，保活频率<=48小时
