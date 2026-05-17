# 抖店12店账号映射

通过邮箱字段做唯一标识，shop_config.db的shop_name必须与此列表一致。

| shop_key | 店铺名 | 邮箱 | 密码 |
|----------|--------|------|------|
| shop_01 | 江西乐群云家居有限公司368专卖店 | sundoudianqijian01@163.com | Yxh6557259 |
| shop_02 | 静世居崇耿家具专卖店 | sundoudianqijian02@163.com | Yxh6557259 |
| shop_03 | 元良乐群云家具专卖店 | sundoudianqijian03@163.com | Yxh6557259 |
| shop_04 | 广州崇耿商贸有限公司专卖店 | sundoudianqijian04@163.com | Yxh6557259 |
| shop_05 | 匠人志崇耿家具专卖店 | sundoudianqijian05@163.com | Yxh6557259 |
| shop_06 | 寄语乐群云专卖店 | sundoudianqijian06@163.com | Yxh6557259 |
| shop_07 | 寄语乐群云商业家具专卖店 | sundoudianqijian07@163.com | Yxh6557259 |
| shop_08 | 元良乐群云实木家具专卖店 | sundoudianqijian08@163.com | Yxh6557259 |
| shop_09 | 宜跑团家具旗舰店 | sundoudianqijian09@163.com | Yxh6557259 |
| shop_10 | 乐群云享 | sundoudian00@163.com | Yxh6557259 |
| shop_11 | 江西乐群云家居有限公司专卖店 | sundoudian10@163.com | Yxh6557259 |
| shop_12 | CAIDAY KESHY商贸家具专卖店 | sundoudian20@163.com | Yxh6557259 |

注意：shop_10的邮箱是 sundoudian00（不是10），shop_12的邮箱是 sundoudian20（不是12）。

## 违规数据字段映射（官方后台 → 数据库）

官方后台列 → 数据库字段：
- 违规对象 → object_name（商品名），object_id（商品ID，hover显示）
- 违规编号 → ticket_id
- 处罚状态 → execute_plans_json → tags[0].label（已处罚/已撤销/暂未处罚）
- 违规原因 → violation_reason
- 处罚方式 → execute_plans_json → title.name，顿号连接（如"商品下架、警告"）
- 情节 → circumstances_level（1=轻微 2=一般 3=严重 4=特别严重）
- 违规时间 → violation_time（unix timestamp → YYYY/MM/DD HH:MM:SS）

## 处罚状态真相源

处罚状态有两个来源，优先级：
1. execute_plans_json的tags[0].label — 最准确，直接来自官方后台标签
2. ticket_status数字映射 — 仅在tags为空时降级使用

ticket_status映射（降级用）：
- 0/1/2/3/5/6 → 已处罚
- 10 → 已撤销
