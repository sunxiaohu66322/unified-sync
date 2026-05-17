# 抖店统一数据库 Schema (doudian_unified.db)

路径: `/home/simon/doudian/doudian_data_collector/doudian_unified.db`
Metadata: `/home/simon/doudian/doudian_data_collector/datasette_metadata.yaml`
归档旧库: `/home/simon/doudian/doudian_data_collector/archive/`

## 表清单与行数 (2026-05-14)

| 表名 | 行数 | 中文描述 |
|------|------|----------|
| shop_config | 12 | 店铺配置（12店基础信息） |
| shop_snapshots | 0 | 每日店铺核心指标快照 |
| violations | 20 | 违规工单明细 |
| violation_overview | 0 | 违规分类汇总 |
| violation_high_freq | 0 | 高频违规原因排行 |
| violation_snapshots | 13 | 违规数量快照+TOP3原因 |
| orders | 20 | 订单明细 |
| products | 0 | 商品信息（空） |
| aftersales | 20 | 售后工单明细 |
| aftersale_counts | 0 | 售后统计 |
| promotions | 40 | 促销活动 |
| promotion_effects | 0 | 促销效果 |
| promotion_overview | 0 | 促销总览 |
| experience_scores | 13 | 体验分记录 |
| todo_counts | 13 | 待办事项计数 |
| daily_overview | 13 | 每日经营概览 |
| shop_finance | 12 | 店铺财务 |
| traffic_data | 0 | 流量数据（空） |
| fetch_logs | 8 | 采集日志 |

## 数据不完整的根因

采集脚本一直没跑通（Cookie过期+验证码+鲁班超时），只采到少量样本数据。
12店每天应有几百单订单、几千条违规，当前只各20条。

## 合并历史

- doudian_v0_violations.db → 最早违规采集
- doudian_v2_data.db → 第二次尝试
- shop_data_v3.db → 第三次
- doudian_v1.db → 第四次（12店配置+概览，shop_config有12行完整数据）
- doudian_v4.db → 第五次（最新schema，字段最丰富，有中文注释字段）
- 以上全部合并到 doudian_unified.db，旧库归档到 archive/

## 启动Datasette

```bash
cd /home/simon/doudian/doudian_data_collector
# 用 terminal(background=true) 启动
datasette doudian_unified.db --metadata datasette_metadata.yaml --host 0.0.0.0 --port 8890
```

访问: http://192.168.0.194:8890
