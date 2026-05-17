---
name: rpa-automation
description: RPA 自动化技能 - 抖音店群运营、拼多多爆款监控、OpenClaw Agent 开发。使用场景：编写自动化脚本、RPA 流程设计、Agent 任务分配。
type: skill
---

# SKILL - RPA 自动化

## 何时使用

当涉及以下主题时，应用本技能：
- **RPA 脚本开发** - Aibote、OpenClaw、图像识别
- **抖音店群运营** - 加价策略、订单履约、店铺同步
- **拼多多监控** - 爆款识别、价格跟踪
- **Agent 协同** - OpenClaw 多 Agent 任务分配
- **Python 自动化** - 定时任务、数据爬取、批量处理

## RPA 三大铁律

### 1. 死循环阻断
```python
MAX_RETRY = 3
MAX_TIMEOUT = 30  # 秒

for i in range(MAX_RETRY):
    try:
        result = do_operation()
        break
    except Exception as e:
        if i >= MAX_RETRY - 1:
            log_error(f"重试 {MAX_RETRY} 次后仍失败: {e}")
            raise  # 抛出异常，不继续死等
        time.sleep(2)
```

**原则**: 绝不允许无限等待。最多 3 次重试，失败就报错。

### 2. 影子确认
```python
def sync_products(shop_id, products):
    """同步商品到店铺

    先打印要做的操作，确认无误再执行
    """
    print(f"[影子确认] 将同步 {len(products)} 个商品到店铺 {shop_id}")
    for p in products:
        print(f"  - 商品 {p['id']}: 价格 {p['price']}")

    # 实际执行
    for p in products:
        do_sync(p)
```

**原则**: 日志先输出要做的操作，再执行。方便排查问题。

### 3. 资源边界
```python
MAX_LOG_SIZE = 100 * 1024 * 1024  # 100MB
MAX_SESSION_FILES = 100

def cleanup_if_needed():
    """检查资源使用，超限则清理"""
    if get_log_size() > MAX_LOG_SIZE:
        rotate_log()
    if count_session_files() > MAX_SESSION_FILES:
        delete_old_sessions()
```

**原则**: 日志文件、会话文件要有清理机制，不能无限增长。

## 抖音店群运营

### 店铺同步流程
```
拼多多爆款监控 → 价格策略计算 → 抖音店铺加价 → 订单履约
```

**关键脚本**:
1. `pdd_monitor.py` - 监控拼多多爆款
   - 定时扫描热销商品
   - 识别新的爆款（销量突增）
   - 输出到监控日志

2. `price_strategy.py` - 加价策略计算
   - 根据成本+利润率计算抖音价格
   - 支持差异化定价策略
   - 输出价格建议表

3. `douyin_sync.py` - 抖音店铺同步
   - 批量上传商品
   - 自动设置价格
   - 验证上传结果

### 订单履约流程
```
抖音新订单 → 自动获取地址信息 → 调用拼多多API下单 → 更新物流信息
```

**关键点**:
- 订单状态实时同步
- 异常订单及时告警
- 物流信息自动更新

## OpenClaw Agent 协同

### Agent 角色划分
| Agent | 职责 | 典型任务 |
|--------|--------|----------|
| 太子路由 | 任务分发 | 接收请求，分配给对应 Agent |
| 选品 Agent | 爆款监控 | 扫描拼多多，识别热销品 |
| 加价 Agent | 价格计算 | 根据策略计算抖音售价 |
| 同步 Agent | 店铺操作 | 上传商品、更新价格 |
| 履约 Agent | 订单处理 | 新订单、物流更新 |
| 监控 Agent | 异常告警 | 监控服务、库存告警 |

### 消息格式
```python
{
    "task_id": "uuid",
    "type": "sync|price|fulfill|monitor",
    "payload": {...},
    "priority": "high|normal|low",
    "deadline": timestamp
}
```

### Agent 通信
```python
# Agent 间通信通过消息队列
queue = RedisQueue("openclaw:tasks")

# 太子路由分配任务
queue.publish({
    "task_id": generate_id(),
    "type": "sync",
    "payload": {"shop_id": 123},
    "priority": "high"
})
```

## Python 自动化模式

### 定时任务模式
```python
import schedule
import time

def monitor_pdd():
    """每 5 分钟监控一次拼多多"""
    products = pdd.get_hot_products()
    if products:
        notify_new_hot_items(products)

schedule.every(5).minutes.do(monitor_pdd)

while True:
    schedule.run_pending()
    time.sleep(60)
```

### 数据处理模式
```python
import pandas as pd

# 批量处理商品数据
df = pd.read_csv("products.csv")

# 矢量化操作，不用循环
df["douyin_price"] = df["pdd_price"] * 1.5  # 50% 加价
df["profit"] = df["douyin_price"] - df["cost"]

# 输出结果
df.to_csv("price_suggestions.csv", index=False)
```

### 网络请求模式
```python
import requests
from retry import retry

@retry(tries=3, delay=2)
def fetch_page(url):
    """带重试的 HTTP 请求"""
    headers = {
        "User-Agent": "Mozilla/5.0...",
        "Referer": url
    }
    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()
    return response.text
```

## 常见问题处理

### 问题 1: RPA 找不到元素
```python
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# 等待元素出现，最多 30 秒
element = WebDriverWait(driver, 30).until(
    EC.presence_of_element_located((By.ID, "price_input"))
)
element.send_keys(price)
```

### 问题 2: 页面加载慢
```python
# 等待页面完全加载
driver.get(url)
WebDriverWait(driver, 30).until(
    lambda d: d.execute_script("return document.readyState") == "complete"
)
```

### 问题 3: 反爬虫拦截
```python
# 使用代理池
proxies = [
    "http://proxy1:port",
    "http://proxy2:port",
]
proxy = random.choice(proxies)
requests.get(url, proxies={"http": proxy}, timeout=30)

# 降低请求频率
time.sleep(random.uniform(1, 3))  # 随机延迟 1-3 秒
```

### 问题 4: 店铺限流
```python
import time
from datetime import datetime

# 在非高峰时段操作
def is_peak_hours():
    """判断是否高峰时段（9-12 点，14-18 点）"""
    hour = datetime.now().hour
    return 9 <= hour < 12 or 14 <= hour < 18

def sync_shop(shop_id):
    if is_peak_hours():
        log("高峰时段，等待...")
        time.sleep(60 * 5)  # 等待 5 分钟
    do_sync(shop_id)
```

## 日志规范

```python
import logging
from datetime import datetime

# 统一日志格式
logging.basicConfig(
    format='%(asctime)s | %(levelname)s | %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    level=logging.INFO
)

def log_operation(op, success=True, detail=""):
    """记录操作日志"""
    level = logging.INFO if success else logging.ERROR
    logging.log(level, f"[{op}] {'✅' if success else '❌'} {detail}")
```

## 相关技能

- `technical_rules.md` - RPA 硬性规则详细说明
- `openclaw_agents.md` - OpenClaw Agent 角色定义
- `user_profile.md` - Simon 的业务模式和偏好
