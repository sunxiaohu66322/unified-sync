---
name: xiaozhu
version: 2.0
description: 小猪编辑器/管理器——抖店服务市场第三方工具，商品/订单数据采集首选，12店统一管理
trigger: 小猪编辑器、小猪管理器、商品数据采集、整店数据下载、批量商品操作
---

# 小猪管理器 Domain Skill

## 定位（主人明确指定）

**小猪是商品/订单数据采集的首选渠道**，不是抖店官方后台。主人原话："抖店的商品数据不要在官方后台拿，又慢又卡。小猪编辑器有整店数据下载，真正的运营是在小猪里。"

但**违规信息和店铺运营信息只有抖店官方后台才有**，小猪没有这些。

## 页面结构
- 顶部导航: 12个店铺快速切换，链接格式 `/c/duo-dian-login?shopId=XXXX`
- 左侧菜单: 商品搬家/抓搬/同步/刷新/云控/1688搬家/库存修改/店铺管家/批量操作
- AUTH_STATUS: hidden input，值为负数表示授权有效
- 授权到期日: 2027-01-15

## 核心数据采集能力

### 商品数据（小猪最强项）
- **整店商品列表**：一键导出所有商品（价格、库存、销量、状态）
- **抓搬**：从其他店铺抓取商品到本店（无货源模式核心功能）
- **商品同步**：多店商品同步
- **商品刷新**：批量刷新商品信息
- **批量修改**：标题/价格/详情/库存批量修改
- **批量删除/下架**：`/c/combainSearch/index`

### 订单数据
- 批量订单导出（比抖店后台快得多）

### 违规管理
- **违规自动删除**：`/c/batchDelItem/manage?miniType=2`（小猪独有功能）

### 店铺管家
- `/c/duodianTrust/list` — 店铺信任管理

## 关键操作

### 切换店铺
```python
# 方式1: 直接导航到店铺登录URL
bc.navigate(f'https://xiaozhu.huanhou.cn/c/duo-dian-login?shopId={shop_id}')

# 方式2: 点击顶部导航中的店铺链接
# snapshot可能看不到（嵌套iframe），用click_at_xy坐标点击
```

### 检查授权状态
```python
# 检查AUTH_STATUS hidden input
r = bc._call('evaluate', script="document.querySelector('input[name=AUTH_STATUS]')?.value")
# 负数=有效，正数=过期
```

### 违规自动删除
```python
bc.navigate('https://xiaozhu.huanhou.cn/c/batchDelItem/manage?miniType=2')
bc.wait_for_network_idle()
snap = bc.snapshot()
# 找到"一键删除"按钮并点击
```

### 整店数据导出（已实现待验证）
1. 切换到目标店铺
2. 进入商品管理页面
3. 找到"导出"或"下载"按钮
4. 等待导出完成，下载文件

**当前实现**：`/home/simon/doudian/doudian_data_collector/import_xiaozhu.py` — 小猪导出CSV→SQLite导入脚本。**待验证**：实际导出格式、字段映射、VIP限制。

### 数据分离已确认（2026-05-12）
| 数据类型 | 来源 | 方式 |
|----------|------|------|
| 商品/订单 | 小猪编辑器 | 导出CSV → import_xiaozhu.py → SQLite |
| 违规/体验分/售后/流量 | 抖店官方后台 | BrowserClaw采集 → database |
| 抖店开放平台API | 待申请 | REST API（需开发者认证） |

## 12个店铺shopId映射表
| # | 店铺名 | shopId |
|---|--------|--------|
| 1 | 江西乐群云家居有限公司专卖店 | 188218891 |
| 2 | 江西乐群家居旗舰店 | 272229118 |
| 3 | 江西乐群业家居旗舰店 | 259936672 |
| 4 | 福建诚发电子商务有限公司专卖店 | 241226187 |
| 5 | 江西志诚发家居专卖店 | 241927354 |
| 6 | 乐群家居旗舰店 | 259982822 |
| 7 | 元乐群云家居专卖店 | 233924096 |
| 8 | 江西乐群云家居有限公司368专卖店 | 229615864 |
| 9 | 江西乐诚发家居专卖店 | 229607299 |
| 10 | 乐群商贸店 | 216391341 |
| 11 | CAIDAY KESHY商贸家居专卖店 | 16117273 |
| 12 | 更多(需升级) | — |

## 功能URL速查
- 商品搬家: `/c/shopCopy/newShoplist`
- 抓搬: `/c/shopCopy/localItemList/{shopId}?count=10`
- 商品同步: `/c/shopCopy/tongbu/{shopId}?count=10`
- 商品刷新: `/c/shopCopy/refreshItemList/{shopId}?count=10`
- 商品云控: `/c/batchCreateYunKu/kulist`
- 1688搬家: `/c/open1688CopyItem/itemList`
- 库存修改: `/c/batchStock/quickForm`
- 店铺管家: `/c/duodianTrust/list`
- 批量删除/下架/修改: `/c/combainSearch/index`
- 违规自动删除: `/c/batchDelItem/manage?miniType=2`

## 授权
- 授权页URL: `https://fuwu.jinritemai.com/authorize?service_id=21236&loginType=1`
- 必须先勾选checkbox: `input.auxo-checkbox-input`
- 然后点确认授权: `button.okButton--as2q6`
- 跳转到: `https://xiaozhu.huanhou.cn/c?checkExpire=true`

## 陷阱
- 小猪管理器页面大量使用iframe，snapshot可能无法获取iframe内内容
- 坐标点击(click_at_xy)是穿透iframe的最佳方案
- 12个店铺共享同一登录态（通过抖店授权），不需要逐店登录
- 小猪没有违规信息和店铺运营数据，这些必须从抖店官方后台采集
- 小猪导出功能可能有数量限制或需要VIP（待验证）
