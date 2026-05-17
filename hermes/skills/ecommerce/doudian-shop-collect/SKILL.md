---
name: doudian-shop-collect
version: 1.0
description: 抖店数据采集统一入口——12店串行CDP采集+分库存储+状态追踪
trigger: 抖店数据采集、采集店铺数据、collect doudian、违规采集、商品导出、订单采集
---

# 抖店数据采集 Skill v1.0

## 概述

统一入口管理12家抖店的数据采集。串行启动Chrome+CDP采集，按数据类型分库存储，支持增量采集和状态追踪。

## 架构

```
Hermes指令 → collect_all.py（统一入口）
                ├── 维度1: 违规管理 (CDP fetch API)
                ├── 维度2: 商品数据 (xlsx导出→解析入库)
                ├── 维度3: 订单管理 (CDP fetch API)
                ├── 维度4: 售后管理 (CDP fetch API)
                └── 维度5: 体验分/经营概览 (CDP fetch API)

存储层: /home/simon/doudian/doudian_data_collector/shops_db/
        ├── shop_01_violations.db
        ├── shop_01_products.db
        ├── shop_01_orders.db
        ├── shop_01_aftersales.db
        ├── shop_01_overview.db
        ├── ... (12店 x 5类型 = 60个db)
        └── collect_status.db (采集状态追踪)
```

## 铁律

1. **串行采集**：1号Linux只有15GB RAM，每次只启动1个Chrome实例，完成采集后关闭再启动下一个
2. **Chrome必须加`--no-proxy-server`**：系统代理会导致抖店后台502
3. **Chrome必须设`DISPLAY=:1`**：无头模式验证码无法处理
4. **体验分=0是正常值**：月交易量未满30单即为0，不要过滤
5. **CDP WebSocket用Python websocket-client**：已验证可行
6. **商品数据优先走xlsx导出**：API分页采集慢且字段不全，xlsx导出是完整数据
7. **鲁班拦截.py文件**：先写/tmp再cp到目标目录

## 12店配置

| 店铺 | 邮箱 | CDP端口 | Profile目录 |
|------|------|---------|-------------|
| shop_01 | sundoudianqijian01@163.com | 19301 | /home/simon/doudian_profiles/shop_01 |
| shop_02 | sundoudianqijian02@163.com | 19302 | /home/simon/doudian_profiles/shop_02 |
| shop_03 | sundoudianqijian03@163.com | 19303 | /home/simon/doudian_profiles/shop_03 |
| shop_04 | sundoudianqijian04@163.com | 19304 | /home/simon/doudian_profiles/shop_04 |
| shop_05 | sundoudianqijian05@163.com | 19305 | /home/simon/doudian_profiles/shop_05 |
| shop_06 | sundoudianqijian06@163.com | 19306 | /home/simon/doudian_profiles/shop_06 |
| shop_07 | sundoudianqijian07@163.com | 19307 | /home/simon/doudian_profiles/shop_07 |
| shop_08 | sundoudianqijian08@163.com | 19308 | /home/simon/doudian_profiles/shop_08 |
| shop_09 | sundoudianqijian09@163.com | 19309 | /home/simon/doudian_profiles/shop_09 |
| shop_10 | sundoudian00@163.com | 19310 | /home/simon/doudian_profiles/shop_10 |
| shop_11 | sundoudian10@163.com | 19311 | /home/simon/doudian_profiles/shop_11 |
| shop_12 | sundoudian20@163.com | 19312 | /home/simon/doudian_profiles/shop_12 |

密码: 全部 Yxh6557259

## 采集维度与API

### 维度1: 违规管理
- 采集URL: `https://fxg.jinritemai.com/ffa/govern-guarantee/regulation`
- API端点: `/governance/shop/penalty/v3/get_ticket_list` (POST)
- 请求体: `{"page": N, "size": 20, "ticket_type": 0}`
- 数据路径: `data.ticket_list`
- 分页: 每页20条，循环到无数据
- 表: violations (ticket_id PRIMARY KEY)

### 维度2: 商品数据（xlsx导出）
- 采集URL: `https://fxg.jinritemai.com/ffa/g/list`
- 流程: 商品管理页→导出查询商品→等待→历史报表页→下载xlsx→解析入库
- 报表页URL: `https://fxg.jinritemai.com/ffa/g/excel`
- 下载按钮: JS `.click()`（不能用CDP鼠标事件，会点到遮罩层）
- Excel列: 商品ID/名称/类目/规格/价格/库存/销量等21列
- 表: goods_export (id AUTOINCREMENT, shop_id NOT NULL)

### 维度3: 订单管理
- 采集URL: `https://fxg.jinritemai.com/ffa/morder/order/list`
- API端点: `/api/order/searchlist` (POST)
- 需点击查询按钮: `click_query=true`
- 数据路径: `data` (list)
- 陷阱: order_id为空时用shop_order_id填充
- 表: orders (shop_key, order_id UNIQUE)

### 维度4: 售后管理
- 采集URL: `https://fxg.jinritemai.com/ffa/maftersale/aftersale/list`
- API端点: `/after_sale/pc/list` (POST)
- 需点击查询按钮: `click_query=true`
- 数据路径: `data.items` → `after_sale_info`子对象
- 陷阱: URL是`/after_sale`不是`/aftersale`；金额单位是分需/100
- 表: aftersales

### 维度5: 体验分/经营概览
- 采集URL: `https://fxg.jinritemai.com/ffa/mshop/homepage/index`
- API端点: `/pc/api/home/homepage` (GET)
- 数据: 体验分(商品/物流/服务)、待发货数、经营数据
- 表: experience_scores, daily_overview, todo_counts

## 命令

```bash
# 全量采集所有店铺所有维度
python3 /home/simon/doudian/doudian_data_collector/collect_all.py --all

# 采集指定店铺
python3 /home/simon/doudian/doudian_data_collector/collect_all.py --shops shop_01 shop_03

# 只采集违规
python3 /home/simon/doudian/doudian_data_collector/collect_all.py --dimension violations

# 只采集商品（xlsx导出）
python3 /home/simon/doudian/doudian_data_collector/collect_all.py --dimension products

# 跳过登录（已确认登录态有效时）
python3 /home/simon/doudian/doudian_data_collector/collect_all.py --skip-login --shops shop_03

# 查看采集状态
python3 /home/simon/doudian/doudian_data_collector/collect_all.py --status
```

## 采集流程（单店）

```
1. start_chrome(shop_key)     # 启动Chrome+CDP
2. check_login()              # 检查登录态，无效则auto_login
3. collect_violations()       # 违规API分页采集
4. collect_products()         # 商品xlsx导出（或API采集）
5. collect_orders()           # 订单API采集
6. collect_aftersales()       # 售后API采集
7. collect_overview()         # 体验分+经营概览
8. stop_chrome()              # 关闭Chrome
9. 更新collect_status.db      # 记录采集时间和结果
```

## 数据库Schema

### violations表
```sql
CREATE TABLE violations (
    ticket_id TEXT PRIMARY KEY,
    shop_id TEXT NOT NULL,
    ticket_type TEXT,
    violation_reason TEXT,
    circumstances_level TEXT,
    ticket_status INTEGER,
    status INTEGER,
    object_id TEXT,
    object_name TEXT,
    object_type INTEGER,
    violation_time INTEGER,
    violation_detail TEXT,
    execute_plans_json TEXT,
    appeal_info_json TEXT,
    suggestion TEXT,
    raw_json TEXT,
    fetch_time TEXT,
    shop_name TEXT DEFAULT ''
);
CREATE INDEX idx_v_reason ON violations(violation_reason);
CREATE INDEX idx_v_type ON violations(ticket_type);
```

### goods_export表
```sql
CREATE TABLE goods_export (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_id TEXT NOT NULL,
    export_time TEXT,
    goods_id TEXT,
    goods_name TEXT,
    cat_1 TEXT, cat_2 TEXT, cat_3 TEXT, cat_4 TEXT,
    goods_type TEXT, goods_group TEXT,
    merchant_code TEXT, sku_code TEXT, sku_id TEXT,
    spec TEXT, ship_time TEXT, price TEXT,
    stock_available TEXT, stock_presale TEXT, stock_ladder TEXT,
    sales TEXT, audit_status TEXT, goods_url TEXT, article_no TEXT,
    imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_g_goods_id ON goods_export(goods_id);
CREATE INDEX idx_g_audit ON goods_export(audit_status);
```

### collect_status表（状态追踪）
```sql
CREATE TABLE collect_status (
    shop_key TEXT,
    dimension TEXT,
    last_collect TEXT,
    record_count INTEGER DEFAULT 0,
    status TEXT DEFAULT 'pending',
    error_msg TEXT DEFAULT '',
    duration_sec INTEGER DEFAULT 0,
    PRIMARY KEY (shop_key, dimension)
);
```

## 陷阱

1. **Chrome启动必须加`--no-proxy-server`** — 系统代理HTTP_PROXY=10.0.0.100:7890会导致抖店后台502
2. **商品xlsx导出"下载报表"按钮必须用JS `.click()`** — CDP鼠标事件会点到弹窗遮罩层
3. **售后API需点击查询按钮** — 不点击不触发请求
4. **order_id为空导致UNIQUE覆盖** — 用shop_order_id填充
5. **售后金额单位是分** — 需/100转为元
6. **CDP端口非持久** — 采集前需确认CDP端口可达
7. **Python websocket-client连CDP可行** — 已验证，不需要Node.js
8. **鲁班拦截.py文件** — 先写/tmp再cp到目标
9. **验证码需人工** — 检测到验证码→双端声音提醒→主人VNC扫码
10. **商品数据优先走xlsx导出** — API字段不全，xlsx是完整21列数据

## 参考文档
- [CDP Fetch API采集模式](references/cdp-fetch-api-patterns.md) — fetch模板、API响应结构、Chrome启动参数、登录流程、xlsx导出流程

## 相关技能
- doudian-browser-manager — 浏览器管理+登录态保活
- doudian-knowledge-base — 抖店知识库查询

## 部署位置
- 采集脚本: `/home/simon/doudian/doudian_data_collector/collect_all.py`
- 分库目录: `/home/simon/doudian/doudian_data_collector/shops_db/`
- 日志目录: `/home/simon/doudian/doudian_data_collector/logs/`
- Profile目录: `/home/simon/doudian_profiles/shop_01~12/`
