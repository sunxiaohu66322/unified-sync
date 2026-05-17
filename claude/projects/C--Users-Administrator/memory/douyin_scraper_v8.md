---
name: douyin-scraper-v8
description: 抖音商城采集器v8核心架构：Fresco缓存URL提取+数据库存储+独立Excel导出
metadata: 
  node_type: memory
  type: project
  originSessionId: c9e39047-c9bf-4533-bf9b-791c7967d0d9
---

抖音商城采集器v8已完成，核心改动：
- 从Fresco缓存提取原始图片URL（不再截图）
- 数据先存SQLite数据库，再用export_excel.py独立导出
- Fresco image_config目录的.cnt文件包含url=映射

**URL分类规则**（categorize_url函数）：
- carousel(主图): ProductCover, www1440-1440, www1200-1200, ecom-shop-material且宽>=1000
- detail(详情图): sellpoint, www750-750, ecom-shop-material且宽>=700
- sku(SKU图): www800-800
- search(过滤): ecom_search, detailpage, product-comment-sign等UI元素
- other: 未匹配的URL

**SKU面板解析关键**：
- Y坐标>900才属于SKU面板区域（避免误识别促销标签如"极速退款"、"包邮"）
- 选项有两种模式：旧版"可选规格1"，新版"未选择XXX"/"已选中XXX"（Button节点）
- 层级标题匹配LAYER_KWS列表：材质/组合/套餐/尺寸/颜色/规格/款式/型号/版型

**已修复的bug**：
1. 第1044行缩进错误（7空格→8空格）
2. update_scrape_log缺少verification_time参数
3. sku_options表缺少sku_preview_url列（需ALTER TABLE迁移）
4. SKU面板误识别促销标签（添加Y>900过滤）
5. SKU选项只匹配旧版模式（添加"未选择/已选中"Button模式）
6. export_excel.py f-string嵌套引号语法错误

**文件位置**：
- 采集器: C:/Users/Administrator/tools/douyin_mall_scraper_v8.py
- 导出器: C:/Users/Administrator/tools/export_excel.py
- 数据库: C:/Users/Administrator/tools/douyin_mall_data/products.db