# CDP Fetch API 采集模式参考

## 核心模式：CDP内fetch → JSON响应 → 分页循环

所有API采集都通过CDP WebSocket在浏览器上下文内执行fetch，绕过反爬和鉴权问题。

### 通用fetch模板

```javascript
(() => {return new Promise((resolve) => {
    fetch('/api/endpoint',
          {method:'POST', headers:{'Content-Type':'application/json'},
           body:JSON.stringify({page:N, size:20})})
    .then(r=>r.json())
    .then(d=>resolve(JSON.stringify(d)))
    .catch(e=>resolve(JSON.stringify({error:e.message})));
});})()
```

### CDP连接流程

1. `http://127.0.0.1:{port}/json/list` → 获取page targets
2. 取第一个type=page的target的webSocketDebuggerUrl
3. `websocket.create_connection(ws_url, timeout=15)`
4. 发送消息: `{"id": N, "method": "Runtime.evaluate", "params": {"expression": js, "returnByValue": True, "awaitPromise": True}}`
5. 匹配响应id获取结果

### CDP Python客户端关键参数

- timeout: 15s（普通操作），120s（等待元素），300s（等待报表生成）
- msg_id: 全局递增，匹配响应
- 下载: `Page.setDownloadBehavior` → `allow` + `downloadPath`

## 各API响应结构

### 违规 `/governance/shop/penalty/v3/get_ticket_list`

```json
{
  "data": {
    "tickets": [...]  // 或 ticket_list / list，需兼容三种key
  }
}
```
ticket字段: ticket_id, ticket_type, violation_reason, circumstances_level, ticket_status, status, object_id, object_name, object_type, violation_time, violation_detail, execute_plans, appeal_info, suggestion

### 订单 `/api/order/searchlist`

```json
{
  "data": [...]  // 直接是数组，或 data.order_list / data.list
}
```
关键陷阱:
- order_id可能为空，用shop_order_id填充
- 金额单位是分，需/100转元
- create_time/pay_time可能是Unix时间戳(>1000000000)需转换
- product_item可能是数组，取[0]
- receiver_info也可能是数组

### 售后 `/after_sale/pc/list`

```json
{
  "data": {
    "items": [...]
  }
}
```
每个item结构:
- after_sale_info: after_sale_id, after_sale_type, after_sale_status, refund_amount(分), refund_post_amount(分), status_deadline
- order_info.related_order_info[0]: product_name, product_id

### 首页概览 `/pc/api/home/homepage`

```json
{
  "data": {
    "shop_score": {  // 或 experience_score
      "product_score": 4.8,
      "logistics_score": 4.7,
      "service_score": 4.9,
      "total_score": 4.8
    },
    "overview": {  // 或 business_overview
      "wait_ship_num": 5,
      "wait_refund_num": 2,
      "today_order_num": 10,
      "today_gmv_amount": 5000.00
    },
    "todo": {  // 或 todo_counts
      "wait_ship_num": 5,
      "wait_refund_num": 2,
      "wait_arbitrate_num": 1
    }
  }
}
```
陷阱: 体验分=0是正常值（月交易<30单）

## Chrome启动参数（已验证）

```bash
google-chrome \
  --remote-debugging-port=1930N \
  --user-data-dir=/home/simon/doudian_profiles/shop_0N \
  --no-proxy-server \          # 铁律：不加会502
  --no-first-run --no-default-browser-check \
  --disable-translate --disable-popup-blocking --disable-infobars \
  --disable-notifications --disable-background-timer-throttling \
  --disable-backgrounding-occluded-windows --disable-renderer-backgrounding \
  --disable-features=TranslateUI,MediaRouter,InterestFeedContentSuggestions \
  --disable-breakpad --no-pings --disable-hang-monitor \
  --disable-prompt-on-repost --disable-client-side-phishing-detection \
  --disable-component-update --disable-default-apps --disable-domain-reliability \
  --disable-sync --metrics-recording-only --password-store=basic \
  --use-mock-keychain --window-size=1920,1080 \
  about:blank
```
环境变量: DISPLAY=:1

## 登录流程

1. 导航到 `https://fxg.jinritemai.com/login/common`
2. 点击"邮箱登录"tab（遍历DOM找文本节点）
3. 填写email/password（用HTMLInputElement.prototype.value setter + input/change事件）
4. 勾选协议checkbox
5. 点击"登录"按钮
6. 等待8秒，dismiss弹窗
7. 检查URL是否包含 `/ffa`（成功）或需要选择企业
8. 企业选择：点击第一个roleItem/enterprise元素

## 弹窗关闭

```javascript
document.querySelectorAll('.ace-ui-modal-close, [class*="dialog-close"], [class*="modal-close"]')
  .forEach(b => { if (b.offsetParent !== null) b.click(); });
document.querySelectorAll('.ace-ui-modal-mask, [class*="overlay-mask"]')
  .forEach(m => m.click());
```

## 商品xlsx导出流程

1. 导航到 `/ffa/g/list`
2. 点击"全部"tab (`#rc-tabs-0-tab-all`)
3. 点击"导出查询商品"按钮
4. 等待"当前导出N个商品"文本出现（最多2分钟）
5. 点击"导出"按钮（drawer内）
6. 导航到 `/ffa/g/excel` 等待报表生成（最多5分钟）
7. `Page.setDownloadBehavior` 设置下载路径
8. 点击"下载报表"按钮（必须JS .click()，不能用CDP鼠标事件）
9. 等待.xlsx文件出现（不含.crdownload临时文件，>100KB）
10. 调用import_goods_xlsx.py导入数据库
