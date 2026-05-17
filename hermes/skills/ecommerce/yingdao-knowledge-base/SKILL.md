---
name: yingdao-knowledge-base
description: 影刀RPA知识库——官方文档+API接口+Python SDK+电商自动化场景，Hermes通过API调度影刀执行店铺操作
version: 2.0
status: active
---

# 影刀RPA知识库

## 概述

影刀RPA重新启用（2026-05-17决策）。原因：AI控制浏览器准确率低、速度慢、成本高；RPA录制回放的确定性操作更适合电商重复性操作（上货、订单处理等）。业内共识：抖音电商操作用AI不行，必须用RPA。

**技术路线**：Hermes通过影刀OAPI调度接口远程启动/监控影刀应用，影刀在3号Windows端执行浏览器自动化操作。

## 影刀OAPI调度接口（核心）

### 鉴权
- **获取Token**: `POST https://api.yingdao.com/oapi/token/v2/token/create`
- 参数: `accessKeyId` + `accessKeySecret`（Content-Type: application/x-www-form-urlencoded）
- 响应: `{"data": {"accessToken": "xxx", "expiresIn": 7199}}`
- Token有效期约2小时

### 启动应用
- **启动Job**: `POST https://api.yingdao.com/oapi/dispatch/v2/job/start`
- Headers: `Authorization: Bearer {accessToken}`
- Body: `{"accountName": "xxx", "robotUuid": "xxx", "params": [{"name": "参数名", "value": "参数值", "type": "str"}]}`
- 响应: `{"data": {"jobUuid": "job-xxx"}}`

### 查询任务状态
- **Job查询**: `POST https://api.yingdao.com/oapi/dispatch/v2/job/query`
- Body: `{"jobUuid": "job-xxx"}`
- 响应: `{"data": {"status": "running|success|failed", "result": {...}}}`

### 启动任务计划
- **Schedule启动**: `POST https://api.yingdao.com/oapi/schedule/v2/task/start`
- Body: `{"scheduleUuid": "计划UUID"}`

### 查询机器人信息
- **Client查询**: `POST https://api.winrobot360.com/oapi/dispatch/v2/client/query`
- Body: `{"accountName": "账号名"}`

### 查询应用参数结构
- **参数查询**: `GET https://api.yingdao.com/oapi/robot/v2/queryRobotParam?robotUuid={uuid}`

### Key获取方式
- **accessKey**: 影刀企业控制台 → API执行 → API配置 → 新增（⚠️ 企业版功能）
- **robotUuid**: 应用详情页/设置中获取
- **scheduleUuid**: 控制台 → 任务管理 → 常规任务计划 → 三点菜单

### 完整调用示例（Python）
```python
import requests
from time import sleep

# Step 1: 获取Token
resp = requests.post(
    "https://api.yingdao.com/oapi/token/v2/token/create",
    headers={"Content-Type": "application/x-www-form-urlencoded"},
    params={"accessKeyId": "xxx", "accessKeySecret": "xxx"}
)
token = resp.json()['data']['accessToken']

# Step 2: 启动应用
resp = requests.post(
    "https://api.yingdao.com/oapi/dispatch/v2/job/start",
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    json={"accountName": "xxx", "robotUuid": "xxx", "params": [{"name": "参数1", "value": "值1", "type": "str"}]}
)
job_uuid = resp.json()['data']['jobUuid']

# Step 3: 轮询状态
while True:
    resp = requests.post(
        "https://api.yingdao.com/oapi/dispatch/v2/job/query",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={"jobUuid": job_uuid}
    )
    result = resp.json()['data']
    if result['status'] in ['success', 'failed']:
        break
    sleep(5)
```

## 影刀指令系统（完整分类）

### 控制流
- 条件判断(IF/ELSE IF/ELSE)、循环(FOR/WHILE/遍历)、等待(延时/元素/页面)、跳出循环、异常处理(TRY/CATCH)

### 网页自动化
- 打开网页、点击元素、输入文本、获取文本、获取属性、执行JS、关闭/切换标签页、滚动、文件上传下载、下拉框、鼠标悬停、拖拽

### 桌面软件自动化
- 点击、输入、获取文本、键盘操作、窗口操作(最小化/最大化/关闭/切换)

### Excel操作
- 启动/打开、写入、读取、自动填充、筛选、排序、Sheet操作、宏操作、保存关闭

### 数据处理
- 变量赋值、字符串处理、列表/字典操作、JSON处理、正则、类型转换

### 操作系统
- 文件/文件夹操作、运行命令行、屏幕解锁、截图、剪贴板

### 鼠标键盘
- 鼠标点击/移动、键盘输入、快捷键、热键监听

### AI相关
- OCR文字识别、图片识别、AI对话、Python代码段

### 其他
- 弹窗/消息框、邮件发送、HTTP请求、数据库操作、翻译、图片水印、PDF操作

## Python SDK (xbot)

```python
import xbot
import xbot_visual
from . import package
from .package import variables as glv

# 网页自动化
web_page = xbot_visual.web.create(web_type="cef", value="https://example.com")

# Excel操作
excel_instance = xbot_visual.excel.launch(
    launch_way="open", driver_way="auto_check",
    open_filename="D:\\file.xlsx", isvisible=True
)
```

### xbot子模块
- `xbot.web` — 网页自动化API
- `xbot.win32` — Windows桌面自动化API
- `xbot.excel` — Excel操作API
- `xbot.log` — 日志API
- `xbot.ai` — AI能力API

## 浏览器自动化

### 支持的浏览器
- **影刀浏览器** — 内置，可静默运行
- **Google Chrome** — 需安装影刀Chrome扩展
- **Microsoft Edge** — 需安装影刀Edge扩展

### 插件安装
影刀客户端 → 头像 → 工具 → 自动化插件 → 选择浏览器安装

## 触发器与定时任务

- **定时触发** — 每日/每周/每月/自定义Cron
- **事件触发** — 特定事件发生时
- **邮件触发** — 收到特定邮件时
- **文件触发** — 文件变化时

## 电商自动化场景（重点）

### 商品管理
- 新品发布、自动上下架、批量修改、SKU价格格式处理

### 订单管理
- 插旗备注、自动退换货、评价管理

### 营销推广
- 大促活动申报、聚划算报名、千牛信息发送

### 数据监控
- 竞品监控、生意参谋数据爬取

### 会员管理
- 物流关怀、催付提醒、短信群发

## Hermes→影刀控制架构

### 两条调度路线

**路线A: OAPI远程调度（企业版）**
```
Hermes (Linux) → OAPI → 影刀云端 → 影刀客户端 (3号Windows) → 浏览器 → 抖店
```

**路线B: URI协议本地调度（社区版可用！）** ⭐ 2026-05-18验证通过
```
Hermes (Linux) → SSH → Start-Process ShadowBot.exe "shadowbot:Run?robot-uuid=XXX" → 影刀客户端 → 浏览器 → 抖店
```

### 社区版URI协议调度（已验证）

**原理**：Windows注册了 `shadowbot:` URI协议，调用 `C:\Program Files\ShadowBot\ShadowBot.exe %1`

**关键区分**：URI调用的是 `ShadowBot.exe`，不是 `ShadowBot.Shell.exe`！
- `ShadowBot.exe` — URI协议入口，位于安装根目录
- `ShadowBot.Shell.exe` — GUI主程序，在 `shadowbot-6.0.30\` 子目录

**调用命令**：
```powershell
Start-Process "C:\Program Files\ShadowBot\ShadowBot.exe" -ArgumentList "shadowbot:Run?robot-uuid=<UUID>"
```

**前置条件**：
- 影刀客户端必须在运行状态（ShadowBot.Shell.exe进程存在）
- 当前登录用户必须有对应机器人的访问权限
- 机器人中配置的Chrome profile必须在本地存在且完整

**验证日志链**（2026-05-18实测）：
```
launcher.log: "start as standalone"
main.log: "new task appName: XXX, taskName: XXX, engine created"
main.log: "python engine started, pid:XXX"
main.log: "robot task XXX started"
```

### OAPI调用流程（企业版）
1. Hermes通过OAPI获取accessToken
2. 调用job/start启动指定影刀应用（可传参）
3. 轮询job/query监控执行状态
4. 获取执行结果，异常时Hermes介入处理

### 前置条件
- **社区版**：URI协议方式可用，无需企业版
- **企业版**：OAPI方式，需要accessKeyId/accessKeySecret
- 3号Windows需安装影刀客户端并保持在线
- 需要为每个业务流程创建影刀应用并获取robotUuid

## BookStack知识库集成（2026-05-18）

影刀知识已同步到BookStack：
- **Book**: 「影刀RPA知识库」(ID=1641, slug=`rpa`)
- **Chapter 1**: 影刀RPA官方文档 (ID=1646) → Page: 完整文档结构 (ID=1648, 408行)
- **Chapter 2**: 影刀OAPI调度接口 (ID=1647) → Page: OAPI完整文档 (ID=1649, 216行)
- **API Token**: `hermes2026api01token` / `HermesApi2026SecretKey`
- **PDF学习指南**: `/home/simon/yingdao-rpa-guide.pdf` (8.8MB扫描件，需OCR提取文本)

### API调用BookStack示例
```bash
curl -H 'Authorization: Token hermes2026api01token:HermesApi2026SecretKey' \
  'http://localhost:8080/api/pages/1648'
```

## 账号信息

- 影刀账号: 18679652388
- 密码: yxh6557259

## 学习资源

- 影刀学院: https://college.yingdao.com/
- 影刀社区: https://www.yingdao.com/community/
- B站教程: https://space.bilibili.com/393215006
- 帮助中心: https://www.yingdao.com/qa/
- 飞书入门: https://acnbxyhm60mi.feishu.cn/wiki/GOnpwWtMpit2MAkzDPzcro4VnPf

## 参考文件

- `references/shadowbot-executables.md` — 影刀安装目录所有exe文件说明、URI协议注册表位置、运行时进程列表
- `references/chrome-profile-and-debugging.md` — Chrome Profile验证机制、影刀日志文件类型与关键模式、数据库结构

## 陷阱与教训

1. **API调度是企业版功能** — 社区版/个人版可能不支持OAPI调度
2. **Token有效期2小时** — 长时间运行需定时刷新
3. **ChromaDB where_document $contains 对中文不可靠** — 搜索中文内容时优先用metadata字段过滤或向量query
4. **环境变量http_proxy破坏国内站访问** — 运行爬虫前必须unset代理
5. **文档站为SPA** — yingdao.com/yddoc是Next.js SPA，无法直接curl爬取，需浏览器渲染
6. **影刀应用必须发版** — 未发版的应用无法在触发器/API中选择
7. **Windows中文文件名SCP失败** — `mcp_win_tools_win_fetch`对中文路径会编码错误，先在Windows上Copy-Item到ASCII名再fetch
8. **PDF学习指南是扫描件** — pdftotext提取失败(8.8MB→2KB文本)，需OCR处理
10. **Chrome profile必须有Secure Preferences** — ShadowBot用 `Secure Preferences` 文件验证Chrome profile。Default profile如果缺少此文件，会报错`指定的用户标识无效,无profile或用户名匹配`。检查方法：`Test-Path "$profilePath\Secure Preferences"`
11. **3号机Chrome profiles** — `Default`(缺Secure Preferences,不可用)、`Profile`(可用)、`Profile 1`(可用)
12. **影刀调试日志路径** — `D:\Users\Administrator\AppData\Local\ShadowBot\log\YYYYMMDD.log`(主日志)、`YYYYMMDD.engine.log`(Python引擎)、`YYYYMMDD.launcher.log`(启动器)、`YYYYMMDD.provider.log`(提供者)
13. **影刀进程列表** — `ShadowBot.Shell.exe`(GUI主程序)、`ShadowBot.ChromeBridge.exe`(Chrome桥接)、`ShadowBot.UIAutomation.Provider.exe`(UI自动化)、`ShadowBot.Explorer.exe`(浏览器)
14. **3号机影刀用户目录有3个账号** — `843226171037548546`(当前登录)、`847222608621301762`(有7个已开发机器人)、`55465977564797673`(无数据)
15. **URI启动需要先确保影刀客户端运行** — SSH看不到桌面窗口(所有ShadowBot进程MainWindowHandle=0,最小化到托盘)。用计划任务方式启动才能访问桌面session
16. **BookStack API Token创建** — 当secret已bcrypt hash无法反推时，在Docker容器内用PHP脚本创建：`docker exec bookstack php /tmp/create_token.php`，避免shell转义`$`字符

## 历史决策记录

- **2026-05-10**: 放弃影刀（平台绑定、未安装、无录像文件）
- **2026-05-17**: 重新启用影刀（AI控制浏览器准确率低/成本高，RPA确定性操作更适合电商，业内共识）
