# 抖店12个账号信息

## 账号汇总

| 店铺 | CDP端口 | User Data目录 | 邮箱 |
|------|---------|--------------|------|
| shop_01 | 19301 | ~/.doudian_browsers/shop_01/User Data | sundoudianqijian01@163.com |
| shop_02 | 19302 | ~/.doudian_browsers/shop_02/User Data | sundoudianqijian02@163.com |
| shop_03 | 19303 | ~/.doudian_browsers/shop_03/User Data | sundoudianqijian03@163.com |
| shop_04 | 19304 | ~/.doudian_browsers/shop_04/User Data | sundoudianqijian04@163.com |
| shop_05 | 19305 | ~/.doudian_browsers/shop_05/User Data | sundoudianqijian05@163.com |
| shop_06 | 19306 | ~/.doudian_browsers/shop_06/User Data | sundoudianqijian06@163.com |
| shop_07 | 19307 | ~/.doudian_browsers/shop_07/User Data | sundoudianqijian07@163.com |
| shop_08 | 19308 | ~/.doudian_browsers/shop_08/User Data | sundoudianqijian08@163.com |
| shop_09 | 19309 | ~/.doudian_browsers/shop_09/User Data | sundoudianqijian09@163.com |
| shop_10 | 19100 | ~/.doudian_browsers/shop_10/User Data | sundoudian10@163.com |
| shop_11 | 19111 | ~/.doudian_browsers/shop_11/User Data | sundoudian11@163.com |
| shop_12 | 19112 | ~/.doudian_browsers/shop_12/User Data | sundoudian12@163.com |

## 统一密码

所有账号密码相同：`Yxh6557259`

## 账号命名规律

- shop_01~09: `sundoudianqijian{i:02d}@163.com`（前缀qijian=启舰）
- shop_10~12: `sundoudian{i}@163.com`

## 历史登录状态（2026-05-07）

从3号Windows的archive_tests记录：
- shop_04~09: logged_in（2026-05-07批量登录成功）
- shop_01~03, 10~12: 需重新验证

## User Data迁移

3号Windows的Cookie/登录态已复制到1号Linux：
- 来源: `C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\shop_XX\User Data`
- 目标: `/home/simon/.doudian_browsers/shop_XX/User Data`

## cookie_keeper.py中的配置

```python
SHOPS = {
    "shop_01": {"cdp_port": 19301, "email": "sundoudianqijian01@163.com"},
    # ... (所有12个店)
}
SHOP_PASSWORD = "Yxh6557259"
```
