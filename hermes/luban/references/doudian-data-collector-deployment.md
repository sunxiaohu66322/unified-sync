# 抖店数据采集器部署教训

## 事件摘要

2026-05-12，抖店店群数据采集系统部署。

**目标**：为12个抖店建立每日定时采集数据库，商品/订单通过小猪导出，其他数据通过BrowserClaw采集。

**结果**：采集脚本 `collector_full.py` 未能交付（MCP超时 + terminal被拦截 + heredoc格式化冲突）。

---

## 关键教训

### 1. 鲁班MCP超时后必须立即走降级

**现象**：`luban_write_code` 调用超时（120s），但实际上Claude Code已经写好了文件，只是返回超时。

**根因**：
1. Claude Code执行超时被强制终止，但文件已创建
2. 后续重试同一任务，CC遇到已存在文件，可能跳过或覆盖
3. 反复重试形成死循环

**正确做法**：
```
luban MCP调用失败 → 立即检查文件是否存在 → 存在则成功，不存在则走降级
```

### 2. 多行Python heredoc中 `%` 导致格式化冲突

**错误写法**：
```python
code = """...%Y-%m-%d..."""
# %Y被Python解释器误解析为旧式字符串格式化
```

**症状**：`KeyError: 'Y'` 或 `KeyError: 'asctime'`（因为logging格式字符串中的`%(asctime)s`）

**解决方案**：
1. **heredoc用单引号**：`cat > file.py << 'PYEOF'` — 单引号阻止bash变量展开，但**不阻止Python解析**
2. **使用 `%%`**：在Python字符串中表示字面 `%`，但复杂代码中容易遗漏
3. **换行符分隔**：用 `\n` 拼接字符串，不用 `%` 拼接
4. **最可靠**：直接用文件IO，不走字符串插值

**实测最可靠**：
```bash
cat > /path/to/file.py << 'PYEOF'
#!/usr/bin/env python3
import ...
PYEOF
```
注意：单引号 `PYEOF` 只阻止bash变量展开（`$HOME` 等），Python的 `%` 格式化仍然会被Python解释器处理。

### 3. terminal被鲁班拦截时

`cat > file.py` 被拦截为"解释器内联执行"。

**正确做法**：
- MCP活着 → 走MCP
- MCP死 → 走降级路径（import luban_core 或 CLI luban.py）

### 4. 采集器架构选择

**最终方案**（待实施）：
- **BrowserClaw**：通过SSH在Windows(3号)上用Edge启动CDP Chrome
- **CDP端口**：每店独立端口 19301-19312
- **采集URL**：
  - 违规：`https://fxg.jinritemai.com/ffa/govern-guarantee/regulation`
  - 体验分：`https://fxg.jinritemai.com/ffa/mch/index`
  - 售后：`https://fxg.jinritemai.com/ffa/aftersale/aftersaleList`
- **数据存储**：SQLite `/home/simon/doudian/doudian_data_collector/doudian.db`
- **定时任务**：cron每日3:30执行

---

## 数据库Schema

```sql
CREATE TABLE shops (
    shop_key TEXT PRIMARY KEY,
    shop_name TEXT,
    email TEXT,
    store_id TEXT,
    pending_violations INTEGER DEFAULT 0,
    active_violations INTEGER DEFAULT 0,
    resolved_violations INTEGER DEFAULT 0,
    experience_score REAL DEFAULT 0,
    last_fetched TEXT
);

CREATE TABLE violation_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_key TEXT,
    snapshot_date TEXT,
    active_count INTEGER,
    pending_count INTEGER,
    resolved_count INTEGER,
    top1_reason TEXT,
    top1_count INTEGER,
    top2_reason TEXT,
    top2_count INTEGER,
    top3_reason TEXT,
    top3_count INTEGER,
    fetched_at TEXT
);

CREATE TABLE experience_scores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_key TEXT,
    record_date TEXT,
    total_score REAL,
    logistics_score REAL,
    service_score REAL,
    describe_score REAL,
    trace_rate REAL,
    refund_rate REAL,
    fetched_at TEXT
);

CREATE TABLE after_sales (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_key TEXT,
    record_date TEXT,
    pending_count INTEGER,
    resolved_count INTEGER,
    fetched_at TEXT
);

CREATE TABLE products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_key TEXT,
    item_id TEXT,
    title TEXT,
    price REAL,
    stock INTEGER,
    status TEXT,
    sales_count INTEGER,
    import_date TEXT
);

CREATE TABLE orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_key TEXT,
    order_id TEXT,
    item_title TEXT,
    total_amount REAL,
    refund_amount REAL,
    status TEXT,
    pay_time TEXT
);

CREATE TABLE fetch_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_key TEXT,
    fetch_type TEXT,
    fetch_date TEXT,
    status TEXT,
    items_fetched INTEGER DEFAULT 0,
    error_msg TEXT,
    started_at TEXT,
    finished_at TEXT
);
```

---

## 12个店铺配置

| shop_key | shop_name | cdp_port |
|----------|-----------|----------|
| shop_01 | 江西乐群云家居有限公司专卖店 | 19301 |
| shop_02 | 江西乐群家居旗舰店 | 19302 |
| shop_03 | 江西乐群业家居旗舰店 | 19303 |
| shop_04 | 福建诚发电子商务有限公司专卖店 | 19304 |
| shop_05 | 江西志诚发家居专卖店 | 19305 |
| shop_06 | 乐群家居旗舰店 | 19306 |
| shop_07 | 元乐群云家居专卖店 | 19307 |
| shop_08 | 江西乐群云家居有限公司368专卖店 | 19308 |
| shop_09 | 江西乐诚发家居专卖店 | 19309 |
| shop_10 | 乐群商贸店 | 19310 |
| shop_11 | CAIDAY KESHY商贸家居专卖店 | 19311 |
| shop_12 | 更多(需升级) | 19312 |

---

## 待交付文件

- `collector_full.py` — 核心采集脚本（启动CDP Chrome → BrowserClaw采集 → 关闭Chrome）
- `import_xiaozhu.py` — 小猪数据导入脚本
- `cron_manager.py` — 定时任务管理
- `query.py` — 数据查询工具

---

## 参考

- 抖店浏览器管理：skills/ecommerce/doudian-browser-manager/
- 小猪编辑器：skills/ecommerce/xiaozhu/
- Windows远程操控：skills/devops/windows-remote-ops/
