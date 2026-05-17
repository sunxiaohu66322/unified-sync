# 抖店 Domain Skill
# BrowserClaw 操作抖店后台的站点专用知识

## 登录页 (fxg.jinritemai.com/login/common)

### 页面结构
- 默认手机验证码模式，必须切换到邮箱登录
- 邮箱switch: `<div class="account-center-switch-button switch-switch false email">` — 无ARIA role，snapshot看不到
- 邮箱输入框: `input[name="email"]`
- 密码输入框: `input[type="password"]`
- 协议checkbox: `input[type="checkbox"]` — 不勾选则登录按钮disabled
- 登录按钮: `button.account-center-action-button`

### CDP自动登录完整流程（2026-05-14实测，纯CDP WebSocket）

**⚠️ 关键：所有浏览器操作在1号Linux执行，3号Windows仅用于播放音乐提醒主人扫码。**

```javascript
// 1. 切换邮箱登录 — 遍历div找文本
await send('Runtime.evaluate', {
  expression: `(function(){ var all = document.querySelectorAll('div'); for(var i=0;i<all.length;i++){ if(all[i].textContent.trim()==='邮箱登录' && all[i].children.length===0){ all[i].click(); return 'clicked'; } } return 'not found'; })()`,
  returnByValue: true
});

// 2. 填写邮箱 — ⚠️ 必须用Input.insertText，不能用dispatchKeyEvent逐字输入！
//    dispatchKeyEvent逐字输入会导致React状态不更新，登录按钮点击无反应
//    Input.insertText是CDP原生方法，正确触发React onChange
//    先点击input聚焦，再用insertText
const emailPos = await send('Runtime.evaluate', {
  expression: `(function(){ var el = document.querySelector('input[name="email"]'); var r = el.getBoundingClientRect(); return r.x+','+r.y+','+r.width+','+r.height; })()`,
  returnByValue: true
});
// 解析坐标 → CDP鼠标点击聚焦
await send('Input.dispatchMouseEvent', { type: 'mousePressed', x, y, button: 'left', clickCount: 1 });
await send('Input.dispatchMouseEvent', { type: 'mouseReleased', x, y, button: 'left', clickCount: 1 });
await new Promise(r => setTimeout(r, 300));
await send('Input.insertText', { text: EMAIL });  // ✅ 正确方式

// 3. 填写密码 — 同上，insertText
// 点击密码框聚焦 → Input.insertText

// 4. 勾选协议 — ⚠️ 必须用CDP鼠标事件，不能用JS .click()！
//    .click()设置checked=true但React状态不更新，登录仍报"请阅读并勾选协议"
//    CDP Input.dispatchMouseEvent模拟真实鼠标点击，React正确响应
const cbPos = await send('Runtime.evaluate', {
  expression: `(function(){ var el = document.querySelector('input[type="checkbox"]'); var r = el.getBoundingClientRect(); return r.x+','+r.y+','+r.width+','+r.height; })()`,
  returnByValue: true
});
// 解析坐标 → CDP鼠标点击
await send('Input.dispatchMouseEvent', { type: 'mousePressed', x: cx, y: cy, button: 'left', clickCount: 1 });
await send('Input.dispatchMouseEvent', { type: 'mouseReleased', x: cx, y: cy, button: 'left', clickCount: 1 });

// 5. 点击登录按钮 — CDP鼠标事件（不是JS .click()）
const btnPos = await send('Runtime.evaluate', {
  expression: `(function(){ var btns = document.querySelectorAll('button'); for(var i=0;i<btns.length;i++){ if(btns[i].textContent.trim()==='登录') { var r = btns[i].getBoundingClientRect(); return r.x+','+r.y+','+r.width+','+r.height; } } return 'not found'; })()`,
  returnByValue: true
});
await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: bx, y: by });
await send('Input.dispatchMouseEvent', { type: 'mousePressed', x: bx, y: by, button: 'left', clickCount: 1 });
await send('Input.dispatchMouseEvent', { type: 'mouseReleased', x: bx, y: by, button: 'left', clickCount: 1 });
```

### ⚠️ CDP登录三大陷阱（2026-05-14踩坑）

1. **Input.insertText vs dispatchKeyEvent**：React受控组件必须用`Input.insertText`。`dispatchKeyEvent`逐字输入虽然DOM value看起来正确，但React内部state没更新，导致登录按钮点击无反应（页面不跳转，无报错）。

2. **Checkbox必须用CDP鼠标事件**：JS `checkbox.click()`或`checkbox.checked=true`只改DOM属性，React状态不更新。登录时仍报"请阅读并勾选协议"。必须用`Input.dispatchMouseEvent`模拟真实鼠标点击。

3. **重复输入问题**：如果页面已有值，再次`Input.insertText`会追加而非替换。必须先Ctrl+A全选+Backspace删除，再insertText。或者先Page.reload刷新页面重新开始。

### 店铺选择页（sundoudian10@163.com等账号）

**触发条件**：一个邮箱绑定多个店铺/主体时，登录后出现选择页面而非直接进后台。

- URL仍是 `https://fxg.jinritemai.com/login/common`（不跳转）
- 两个卡片: `[class*="index_roleItem"]`
  - 卡片1: **抖店工作台** — 店铺名+子账号+店铺类型+正常营业
  - 卡片2: **企业工作台** — compass_xxx + 超级管理员
- **必须点击卡片1（抖店工作台）！** 点击卡片2进入企业工作台（不是抖店后台）
- 点击后跳转到: `https://fxg.jinritemai.com/ffa/mshop/homepage/index`
- CDP点击方式：获取roleItem的getBoundingClientRect → CDP鼠标事件点击

### 操作序列（BrowserClaw方式，备用）
```python
# 1. 切换邮箱登录（snapshot盲区，必须用CDP直连或click_by_text）
bc.click_by_text('邮箱登录')  # ← 优先用这个！

# 2. 填写邮箱密码（用fill_input确保React受控组件更新）
bc.fill_input('input[placeholder*="邮箱"]', 'sundoudianqijian01@163.com')
bc.fill_input('input[type="password"]', 'Yxh6557259')

# 3. 勾选协议
bc.click_by_role('checkbox')

# 4. 点击登录
bc.click_by_text('登录')

# 5. GeeTest验证码 — iframe内，坐标点击穿透
shot = bc.screenshot_to_file()
bc.drag(start_x, start_y, end_x, end_y, steps=15)
```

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
