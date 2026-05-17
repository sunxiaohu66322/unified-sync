# 抖店违规管理 API — 全量采集参考

## API端点
```
POST https://fxg.jinritemai.com/governance/shop/penalty/v3/get_ticket_list
```

## 请求体
```json
{
  "condition": {"penalty_type": "all", "quick_select": "all"},
  "sort": {"sort_type": 1, "sort_params": "ticket_create_time_range"},
  "standard_ticket_type": "penalty",  // penalty=违规, warning=预警
  "page": 0,  // 从0开始
  "page_size": 10
}
```

## 响应结构（关键字段）
```json
{
  "code": 0,
  "data": {
    "ticket_list": [{
      "tid": "工单ID",
      "ticket_type": "penalty/warning",
      "ticket_type_desc": "违规/预警",
      "violation_reason": "违规原因编码",
      "violation_reason_desc": "违规原因中文描述",
      "penalty_status": 6,
      "penalty_status_desc": "待执行",
      "deduct_score": 12,
      "pay_amount": 0,
      "ticket_create_time": "2026-04-28 00:00:00",
      "ticket_update_time": "2026-04-28 00:00:00",
      "rule_link": "https://...",
      "rule_name": "规则名称",
      "handle_status": 0,
      "handle_status_desc": "未处理"
    }],
    "total": 20
  }
}
```

## 采集方式
**必须在浏览器上下文中调用fetch API**（Cookie自动携带），不能从外部直接调用。

流程：
1. Playwright `launch_persistent_context` 启动Chrome（`channel="chrome"` + 系统Chrome路径）
2. 导航到 `https://fxg.jinritemai.com/ffa/govern-guarantee/regulation`
3. 等页面加载完成
4. `page.evaluate()` 在浏览器上下文中调用fetch API
5. 逐页抓取（page从0递增），直到返回数据为空或达到total
6. 存入SQLite：`violations.db` → `violations`表（18列）

## Playwright Chrome启动陷阱

**Playwright自带Chromium与抖店User Data目录不兼容，启动即崩溃（exitCode=2147483651）！**

必须用系统Chrome：
```python
browser = playwright.chromium.launch_persistent_context(
    user_data_dir=user_data_dir,
    channel="chrome",  # ← 关键！用系统Chrome而非Playwright自带Chromium
    headless=False,
    args=["--disable-blink-features=AutomationControlled"]
)
```

User Data目录：`C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\{shop_id}\User Data`

如果doudian-rpa已启动Chrome实例，同一User Data目录会被锁定。先杀Chrome再启动新实例。

## 采集脚本位置
- 3号Windows: `C:\Users\Administrator\doudian_scripts\fetch_all_violations_v2.py`
- 支持 `--resume` 参数增量采集

## 数据概览（2026-05-14首次采集）
- 总违规数：4,686条
- 9个店铺有数据（shop_10/11/12未登录跳过）
- shop_03最多：1,947条
- 主要违规原因：商品属性/商品信息存在不一致(4263)、虚构优惠折扣(104)、价格违规(66)

## ⚠️ API响应字段 vs 数据库字段 vs 前端字段映射

API原始响应有`penalty_status`/`deduct_score`/`pay_amount`/`handle_status`等字段，但存入violations.db时这些字段被序列化进了`raw_json`和`execute_plans_json`。前端dashboard期望的字段需要从这些JSON列解析：

| API字段 | 数据库字段 | 前端展示 | 解析方式 |
|---------|-----------|---------|---------|
| penalty_status | 无独立列 | ticket_status | 直接用ticket_status |
| penalty_status_desc | 无独立列 | ticket_status_label | TICKET_STATUS_MAP映射 |
| deduct_score | 无独立列 | - | raw_json中可提取 |
| pay_amount | 无独立列 | - | raw_json中可提取 |
| handle_status | 无独立列 | - | raw_json中可提取 |
| execute_plans[].title.name | execute_plans_json | penalty_desc | json.loads后提取 |
| execute_plans[].title.tags[].label | execute_plans_json | penalty_status_label | json.loads后提取 |
| violation_reason_desc | violation_reason | violation_reason | 直接用 |
| object_name | object_name | object_name | 直接用 |

**教训**：写dashboard前必须先确认数据库实际字段，不能假设API响应字段直接映射到数据库列。
