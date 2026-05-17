# 抖店数据采集系统架构与状态

## 目录结构
```
/home/simon/doudian/doudian_data_collector/
├── api_server.py          # Flask API (端口8890，读violations.db + shop_config.db)
├── dashboard.html         # 暗色主题看板（按店铺Tab筛选+双筛选+分页）
├── collector_core.py      # BrowserClaw/CDP核心采集（有SyntaxError，line 270）
├── collector_v4.py        # 采集v4版（432行，CDP Network拦截架构，主力脚本）
├── shop_data_collector_linux.py  # Linux版采集器（425行，VNC+Playwright，备用）
├── violations.db          # 违规专用库 (20MB, 4686条)
├── doudian_unified.db     # 统一库 (1.6MB, 19表，大部分空)
├── shop_config.db         # 12店配置（shop_key, shop_id, shop_name, email, xiaozhu_shop_id, cdp_port, priority）
├── orders.db / products.db / aftersales.db / promotions.db  # 分库
├── logs/collect.log       # 采集日志
├── logs/cron.log          # Cron执行日志
```

## 数据库状态（2026-05-14）

### violations.db — 违规专用库
- 4686条记录，时间跨度 2025-06-21 ~ 2026-05-14
- 9个店有数据（shop_10/11/12未登录跳过）
- shop_03最多: 1947条，shop_04: 1444条，shop_07: 851条
- **shop_name已同步真实店名**（从shop_config.db更新，非"店铺1"占位符）

### violations表结构
```sql
CREATE TABLE violations (
    ticket_id TEXT PRIMARY KEY,
    shop_id TEXT NOT NULL,
    ticket_type TEXT,
    violation_reason TEXT,
    circumstances_level TEXT,
    ticket_status INTEGER,  -- 0=待处理,1=处理中,2=待整改,3=待整改,5=整改中,6=待执行,10=已撤销
    status INTEGER,
    object_id TEXT,
    object_name TEXT,
    object_type INTEGER,  -- 1=店铺, 2=商品
    violation_time INTEGER,  -- unix timestamp
    violation_detail TEXT,
    execute_plans_json TEXT,  -- JSON数组，含处罚详情（商品封禁/冻结货款等）
    appeal_info_json TEXT,
    suggestion TEXT,  -- 平台规则链接/建议
    raw_json TEXT,
    fetch_time TEXT,
    shop_name TEXT DEFAULT ''  -- 已同步真实店名
);
-- 索引: idx_shop_id, idx_violation_reason, idx_ticket_type, idx_fetch_time
```

### execute_plans_json结构
```json
[{
  "execute_type": 20004,
  "title": {
    "name": "商品封禁",
    "tags": [{"type": 3, "label": "已撤销"}]
  },
  "description": "执行时间：2026/04/30 19:10"
}]
```
- execute_type: 20004=商品封禁, 101638=冻结已结算货款, 101189=停止未结算货款结算
- tags[].label: 已撤销/待执行/已执行
- API层解析为 penalty_desc（处罚内容摘要）和 penalty_status_label（处罚状态标签）

### shop_config.db — 12店配置
| shop_key | shop_name | shop_id | cdp_port |
|----------|-----------|---------|----------|
| shop_01 | 江西乐群云家居有限公司专卖店 | 188218891 | 19301 |
| shop_02 | 江西乐群家居旗舰店 | 272229118 | 19302 |
| shop_03 | 江西乐群业家居旗舰店 | 259936672 | 19303 |
| shop_04 | 福建诚发电子商务有限公司专卖店 | 241226187 | 19304 |
| shop_05 | 江西志诚发家居专卖店 | 241927354 | 19305 |
| shop_06 | 乐群家居旗舰店 | 259982822 | 19306 |
| shop_07 | 元乐群云家居专卖店 | 233924096 | 19307 |
| shop_08 | 江西乐群云家居有限公司368专卖店 | 229615864 | 19308 |
| shop_09 | 江西乐诚发家居专卖店 | 229607299 | 19309 |
| shop_10 | 乐群商贸店 | 216391341 | 19310 |
| shop_11 | CAIDAY KESHY商贸家居专卖店 | 16117273 | 19311 |
| shop_12 | 更多(需升级) | - | 19312 |

## API端点（api_server.py v2 — 2026-05-14重写）
- `GET /` — 暗色主题看板（dashboard.html）
- `GET /api/overview?shop_id=xxx` — 店铺违规概览
- `GET /api/violations?shop_id=xxx&ticket_type=xxx&ticket_status=xxx&page=1&page_size=20` — 违规列表（分页，page从1开始）
- `GET /api/shops` — 店铺配置列表（从shop_config.db读取）
- ticket_status映射: {0:"待处理", 1:"处理中", 2:"待整改", 3:"待整改", 5:"整改中", 6:"待执行", 10:"已撤销"}
- ticket_type映射: {"penalty":"罚单", "warning":"警告", "deduct":"扣分", "ban":"封禁", "restrict":"限制"}
- object_type映射: {1:"店铺", 2:"商品"}
- violation_time自动转为可读格式
- execute_plans_json解析为penalty_desc（处罚内容摘要）和penalty_status_label（处罚状态标签）
- violations API返回格式: {total, page, page_size, pages, data:[...]}

### ⚠️ Flask debug模式陷阱
- `debug=True`会启动Werkzeug reloader，检测到同机器其他Python文件变化时自动重启并可能崩溃
- **必须用`debug=False`启动**
- 启动命令: `cd /home/simon/doudian/doudian_data_collector && nohup python3 api_server.py > /tmp/api_server.log 2>&1 &`
- 日志: `/tmp/api_server.log`
- 端口: 8890

### Dashboard功能
- 顶部总览卡片：违规总数/待处理/已撤销/涉及店铺/违规类型数
- 违规原因分布网格（TOP12）
- 店铺Tab筛选（按违规数降序，点击切换，显示数量）
- 工单类型+处理状态双筛选下拉
- 违规列表表格：店铺|工单类型|违规原因|违规商品|处理状态|处罚内容|处罚状态|违规时间
- 分页导航（首页/上一页/页码/下一页/末页）
- API地址自动用`location.origin`（不再硬编码IP）

## Cookie保活状态（2026-05-14检查）
- shop_01~09: cookie_valid=True
- shop_10~12: re_login_success但跳到企业选择页（dmall.jinritemai.com/ffa/portal/join）
- 保活频率应<=48小时
- MCP工具: `mcp_doudian_rpa_doudian_cookie_keepalive(action="status")`

## 待解决问题
1. ~~Flask API未启动~~ → 已启动在8890端口
2. CDP端口19301~19303全部不通，浏览器实例未启动，collector_v4.py无法采集
3. collector_core.py有SyntaxError（line 270 unterminated string）
4. shop_10~12登录态不稳定（跳企业选择页而非工作台）
5. products.db数据量为0，商品数据采集未实现
6. 分库与统一库并存，数据关系未理清

## 违规数据分布（按店铺）
| 店铺 | 违规数 | 主要违规原因 |
|------|--------|-------------|
| shop_03 江西乐群业家居旗舰店 | 1947 | 商品属性不一致、商品资质缺失、发布违禁商品 |
| shop_04 福建诚发电子商务有限公司专卖店 | 1444 | 价格宣传虚假、商品属性不一致、商品资质缺失 |
| shop_07 元乐群云家居专卖店 | 851 | 发布违禁商品、商品属性不一致、价格宣传虚假 |
| shop_05 江西志诚发家居专卖店 | 151 | 仿冒名人宣传、商品属性不一致 |
| shop_02 江西乐群家居旗舰店 | 141 | 商品资质缺失、商品主图不明确 |
| shop_01 江西乐群云家居有限公司专卖店 | 74 | 诱导第三方、不当使用专利权 |
| shop_06 乐群家居旗舰店 | 30 | 未经准入、仿冒名人宣传 |
| shop_09 江西乐诚发家居专卖店 | 28 | 发布违禁商品、不当使用商标权 |
| shop_08 江西乐群云家居有限公司368专卖店 | 20 | 发布违禁商品、价格宣传虚假 |

## Cronjob调度
- "抖店Cookie保活巡检" — 每6小时
- "抖店数据每日采集" — 每天8:00（但collector_core.py有SyntaxError，无法执行）
