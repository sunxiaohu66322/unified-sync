# 抖店数据采集器参考文档

## 数据库路径
`/home/simon/doudian/doudian_data_collector/doudian.db`

## 表结构

### shops — 店铺基础表
```sql
CREATE TABLE shops (
    shop_key TEXT PRIMARY KEY,   -- shop_01 ~ shop_12
    shop_id TEXT,               -- 抖店 store_id
    shop_name TEXT,             -- 店铺名
    email TEXT,
    experience_score REAL DEFAULT 0,
    listed_count INTEGER DEFAULT 0,
    pending_violations INTEGER DEFAULT 0,
    active_violations INTEGER DEFAULT 0,
    resolved_violations INTEGER DEFAULT 0,
    last_fetched TEXT
);
```

### violation_snapshots — 违规快照
```sql
CREATE TABLE violation_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_key TEXT, snapshot_date TEXT,
    active_count, pending_count, resolved_count INTEGER,
    top1_reason TEXT, top1_count INTEGER,
    top2_reason TEXT, top2_count INTEGER,
    top3_reason TEXT, top3_count INTEGER,
    fetched_at TEXT,
    UNIQUE(shop_key, snapshot_date)
);
```

### violations — 违规明细
```sql
CREATE TABLE violations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_key TEXT, snapshot_date TEXT,
    item_id TEXT, item_name TEXT,
    reason TEXT, penalty TEXT, status TEXT,
    violation_date TEXT, detail_url TEXT,
    fetched_at TEXT
);
```

### experience_scores — 体验分
```sql
CREATE TABLE experience_scores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_key TEXT, record_date TEXT,
    total_score REAL, logistics_score REAL,
    service_score REAL, describe_score REAL,
    trace_level TEXT, trace_rate REAL, refund_rate REAL,
    fetched_at TEXT,
    UNIQUE(shop_key, record_date)
);
```

### after_sales — 售后工单
```sql
CREATE TABLE after_sales (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_key TEXT, snapshot_date TEXT,
    order_id TEXT, type TEXT, reason TEXT, status TEXT,
    amount REAL, create_time TEXT, resolve_time TEXT,
    fetched_at TEXT
);
```

### traffic_data — 流量数据
```sql
CREATE TABLE traffic_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_key TEXT, snapshot_date TEXT,
    pv, uv, avg_stay_seconds, bounce_rate INTEGER,
    order_count, gmv, conversion_rate REAL,
    source_breakdown TEXT,
    fetched_at TEXT,
    UNIQUE(shop_key, snapshot_date)
);
```

### products — 商品（由小猪编辑器导入，非抖店后台采集）
```sql
CREATE TABLE products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_key TEXT, import_date TEXT,
    item_id TEXT, title TEXT,
    price REAL, cost_price REAL, stock INTEGER, status TEXT,
    category TEXT, sales_count INTEGER, pics TEXT,
    create_time TEXT, update_time TEXT,
    fetched_at TEXT
);
```

### orders — 订单（由小猪编辑器导入）
```sql
CREATE TABLE orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_key TEXT, import_date TEXT,
    order_id TEXT UNIQUE,
    item_id TEXT, item_title TEXT, sku_id TEXT,
    quantity INTEGER, unit_price REAL, total_amount REAL, refund_amount REAL,
    status TEXT, pay_time TEXT, ship_time TEXT, finish_time TEXT,
    buyer_nickname TEXT, receiver_name TEXT, receiver_phone TEXT, receiver_addr TEXT,
    logistics_company TEXT, logistics_no TEXT, create_time TEXT,
    fetched_at TEXT
);
```

### fetch_logs — 采集日志
```sql
CREATE TABLE fetch_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_key TEXT, fetch_type TEXT, fetch_date TEXT,
    status TEXT, items_fetched INTEGER DEFAULT 0,
    error_msg TEXT, started_at TEXT, finished_at TEXT
);
```

### shop_config — 店铺配置
```sql
CREATE TABLE shop_config (
    shop_key TEXT PRIMARY KEY,
    shop_id TEXT, shop_name TEXT, email TEXT,
    xiaozhu_shop_id TEXT, cdp_port INTEGER, priority INTEGER DEFAULT 1
);
```

## 采集方式

### 第一层：抖店官方后台（CDP/Playwright）
- 违规快照：`/ffa/shop/violation/list`
- 体验分：`/ffa/mshop/homepage/index`（主页卡片）
- 售后工单：`/ffa/aftersale/order/list`
- 流量统计：`/ffa/datacenter/flow`（或`/datacenter`）

### 第二层：小猪编辑器（商品/订单数据）
- `import_xiaozhu.py` — 小猪导出文件导入DB

## 查询命令
```bash
cd /home/simon/doudian/doudian_data_collector
python query.py summary      # 汇总
python query.py violations   # 违规
python query.py experience   # 体验分
python query.py products --shop shop_01
python query.py orders --shop shop_01 --days 7
```

## 当前状态（2026-05-12）
- 数据库已建，所有表已创建
- shops表12店已入库
- 所有数据表为空（0条记录）
- ** blocker：shop_01(sundoudian00@163.com)的User Data为空，账号密码未确认，无法登录**

## 关键页面URL
- 抖店登录：`https://fxg.jinritemai.com/login/common`
- 抖店主页：`https://fxg.jinritemai.com/ffa/mshop/homepage/index`
- 商品列表：`https://fxg.jinritemai.com/ffa/product/list`
- 违规管理：`https://fxg.jinritemai.com/ffa/shop/violation/list`
- 售后工单：`https://fxg.jinritemai.com/ffa/aftersale/order/list`
