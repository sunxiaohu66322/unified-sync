# 抖店分库架构 (2026-05-14)

路径: `/home/simon/doudian/doudian_data_collector/`
归档旧库: `/home/simon/doudian/doudian_data_collector/archive/`

## 按业务类型分库（主人要求）

| 数据库 | 文件 | 表数 | 数据量 | 中文说明 |
|--------|------|------|--------|----------|
| shop_config | shop_config.db | 1 | 12行 | 店铺配置（12店基础信息） |
| violations | violations.db | 4 | 20+13行 | 违规工单+概览+高频原因+快照 |
| orders | orders.db | 1 | 20行 | 订单明细 |
| aftersales | aftersales.db | 2 | 20行 | 售后工单+统计 |
| business | business.db | 5 | 13+13行 | 经营概览+体验分+待办+流量+快照 |
| finance | finance.db | 1 | 12行 | 资金余额 |
| promotions | promotions.db | 3 | 40行 | 促销活动+效果+总览 |
| products | products.db | 1 | 0行 | 商品信息（空） |
| fetch_logs | fetch_logs.db | 1 | 8行 | 采集日志 |

## 数据不完整的根因

采集脚本一直没跑通（Cookie过期+验证码+鲁班超时），只采到少量样本数据。
12店每天应有几百单订单、几千条违规，当前只各20条。

## 启动命令

```bash
cd /home/simon/doudian/doudian_data_collector

# Datasette API (terminal background=true)
datasette shop_config.db violations.db orders.db aftersales.db business.db finance.db promotions.db products.db fetch_logs.db \
  --port 8890 --host 0.0.0.0 --cors --setting suggest_facets off

# HTML看板 (terminal background=true)
python3 -m http.server 8891 --bind 0.0.0.0
```

主人访问: http://192.168.0.194:8891/dashboard.html
API调试: http://192.168.0.194:8890

## 合并历史

- 5个旧版本db → 先合并为doudian_unified.db → 再按业务类型拆分为9个独立库
- 旧库全部归档到 archive/ 目录
