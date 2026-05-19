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

### 3号机机器人列表（来源：user.db3 → developmentsync_apps_v2表，2026-05-18提取）

| UUID | 名称 | 用途 |
|---|---|---|
| 35f5adbe-5a64-40b6-b6b0-00b5fc70ef6a | 上货1.8-edge浏览器-⑥-无上传 | ⑥号店上货(无上传版) |
| 8647dfa8-ea13-4f3f-a090-869877efd6f8 | 上货1.8-edge浏览器-⑦-无品牌 | ⑦号店上货(无品牌) |
| 78f9cb2e-42cd-4479-a9e4-325dcb1979d7 | 上货1.8-edge浏览器-⑦-寄语-无上传 | ⑦号店上货(寄语) |
| 592ed3a7-891a-49ac-9087-94c4a52de2f8 | 上货1.8-edge浏览器-⑧-乐群云家居-无上 | ⑧号店上货 |
| 8d34569f-3563-4476-ad82-ad879d72b15e | 上货1.8-edge浏览器-⑥ | ⑥号店上货(完整版) |
| 09118fe2-ddef-4fc2-b98b-97ac43230fe2 | 03----每日限时限量购活动 | 限时限量购活动 |
| f3aeedbd-fecf-4fba-82b2-d64d0f6ddb36 | 02----------商品中心-采集解析搜索关键词 1.1 | 商品关键词采集 |

**归属**: 乐群好佳优选13097145887

**⚠️ UUID区分**：`developmentsync_apps_v2.uuid` = 机器人定义UUID（URI调用用），`tasks.uuid` = 每次执行的运行UUID（查日志用）。两者不同！

**数据库路径**：
- 机器人定义: `…\users\847222608621301762\user.db3` → `developmentsync_apps_v2`
- 运行记录: `…\users\847222608621301762\tasks.db3` → `tasks`
- ⚠️ 只有用户ID `847222608621301762` 下有机器人数据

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
- **内容**: 3411篇页面 + 462个章节（从影刀官方文档站爬取，0错误）
- **章节覆盖**: 快速入门、功能文档、指令文档(网页自动化/循环/等待/条件判断/鼠标键盘/数据处理/Excel/操作系统等)、接口文档(xbot SDK)、开放API、专题文档(编码版/Python基础)、解决方案、常见问题、管理文档
- **自定义页面**: URI协议远程调度方法(ID=1672)、MCP Server与API集成方案(ID=1673)、实战部署与故障排查(ID=9432)
- **API Token**: `hermes_final_01` / `Hermes2026Secret!` (2026-05-18恢复)
- **爬取脚本**: `/home/simon/shadowbot_docs/crawl_docs.py`
- **导入脚本**: `/home/simon/shadowbot_docs/batch_import.py`
- **原始数据**: `/home/simon/shadowbot_docs/raw/` (3417个.md + .json文件)
- **状态数据库**: `/home/simon/shadowbot_docs/crawl_state.db`

### API调用BookStack示例
```bash
curl -H 'Authorization: Token hermes_final_01:Hermes2026Secret!' \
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
- `references/doc-crawl-api.md` — 影刀官方文档爬取API发现过程（Next.js SPA逆向）、Tiptap JSON转Markdown、BookStack API Token恢复（bcrypt hash shell转义陷阱）、BookStack v26表结构变化
- `references/rpa-gateway-deployment.md` — rpa-gateway-yingdao在3号机的完整部署记录、已注册机器人清单、端到端验证结果、从Hermes调用的具体命令

## 陷阱与教训

### BookStack API Token恢复（2026-05-18验证）

当BookStack API token的secret丢失（数据库里存的是bcrypt hash，无法反推明文），需要通过PHP tinker在Docker容器内重建：

```bash
# 1. 用Hash::make生成正确的bcrypt hash（必须在PHP环境内，shell的$会被吃掉）
docker exec bookstack php /app/www/artisan tinker --execute="echo bcrypt('新密码');"

# 2. ⚠️ 不要直接用SQL更新！shell的$2y$12$会被解释为变量，hash被截断
# 错误：mariadb -e "UPDATE api_tokens SET secret='$2y$12$...' WHERE ..."  ← $被吃掉

# 3. 正确方式：用tinker的DB facade直接更新
docker exec bookstack php /app/www/artisan tinker --execute="
\$hash = \\Illuminate\\Support\\Facades\\Hash::make('新密码');
\\Illuminate\\Support\\Facades\\DB::table('api_tokens')->where('token_id', 'token_id_here')->update(['secret' => \$hash]);
echo 'Updated with: ' . \$hash;
"

# 4. 验证API
curl -s -H 'Authorization: Token token_id_here:新密码' 'http://localhost:8080/api/books'
```

**BookStack v26变化**：
- 表结构变了：`pages`/`chapters` 表不存在，改用统一的 `entities` 表（type字段区分page/chapter）
- Book的contents用 `GET /api/books/{id}` 返回的 `chapters` 数组（含嵌套pages），不是单独的 `/api/books/{id}/contents` endpoint
- 创建token页面的form action是 `/api-tokens/{userId}/create`（无context参数），POST后重定向到 `/api-tokens/{userId}/{tokenId}`
- `curl -L` 跟随重定向时会把POST变GET，需要先 `-D` 捕获Location再单独GET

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

## 影刀官方MCP Server（社区版可用）

**项目**: `ying-dao/yingdao_mcp_server` (GitHub 82★, npm: `yingdao-mcp-server@0.0.1`)

### 本地模式（社区版✅）
```bash
RPA_MODEL=local
SHADOWBOT_PATH=C://Program Files//ShadowBot//ShadowBot.exe
USER_FOLDER={影刀用户文件夹路径}
```

**3个MCP工具**:
1. `queryApplist` — 扫描 `{USER_FOLDER}/apps/*_Release/xbot_robot/package.json` 获取应用列表
2. `queryRobotParam` — 读取 `main.flow.json` 获取参数定义
3. `runApp` — `spawn(ShadowBot.exe, ["shadowbot:Run?robot-uuid={uuid}"])` 启动应用

**原理**: 底层就是 `shadowbot:Run` URI协议，跟SSH方案相同。MCP只多了应用列表发现能力。

### 开放API模式（仅企业版）
6个工具: uploadFile, queryRobotParam, queryApplist, startJob, queryJob, queryClientList

### 安装
```bash
# Stdio模式
npm install -g yingdao-mcp-server
npx yingdao-mcp-server

# SSE模式
git clone https://github.com/ying-dao/yingdao_mcp_server.git
cd yingdao_mcp_server && npm install && npm run build
npm run start:server  # 默认端口3000
```

## rpa-gateway-yingdao（推荐的REST API方案）

**项目**: `xiaodonghsu/rpa-gateway-yingdao` (GitHub)

**功能**: Python + FastAPI 把社区版影刀封装为REST API服务。
- API Key鉴权、机器人注册表、任务排队（单并发）
- SQLite状态持久化、日志记录、结果文件轮询
- **自动检测影刀设计器是否打开**（打开时无法运行机器人）
- **自动检测是否有任务在运行**（防止冲突）

**配置** (.env):
```
API_KEY=your_api_key
SHADOWBOT_INSTALL_PATH=C:\Program Files\ShadowBot
SHADOWBOT_USER_PATH=D:\Users\Administrator\AppData\Local\ShadowBot\users\847222608621301762
```

**启动**:
```powershell
uv run uvicorn app.main:app --port 8088
```

**API接口**:
- `GET /rpa/health` — 健康检查
- `GET /rpa/robots` — 机器人列表
- `POST /rpa/run` — 执行机器人
- `GET /rpa/config` — Web配置页面

**3号机部署状态**: ✅ 已部署运行（2026-05-18）
- 路径: `C:\Users\Administrator\rpa-gateway-yingdao`
- 端口: 8088
- API_KEY: `hermes_rpa_2026`
- 配置密码: admin / Hermes2026!
- 启动方式: `Invoke-WmiMethod -Class Win32_Process -Name Create -ArgumentList 'cmd /c cd C:\Users\Administrator\rpa-gateway-yingdao && python run_server.py > logs\gateway.log 2>&1'`
- 已注册7个机器人（见下方机器人列表）

**API接口**:
- `GET /rpa/health` — 健康检查
- `GET /rpa/robots` — 机器人列表
- `POST /rpa/run` — 执行机器人 `{"robot_name": "机器人名"}`
- `GET /rpa/jobs/{job_id}` — 查询任务状态
- `GET /rpa/config` — Web配置页面

**从Hermes调用（SSH方式）**:
```bash
# 运行机器人
ssh administrator@192.168.0.107 "chcp 65001 >nul && python -c \"import urllib.request,json; r=urllib.request.Request('http://localhost:8088/rpa/run',data=json.dumps({'robot_name':'上货1.76_云迁_20250811235550'}).encode()); r.add_header('X-API-Key','hermes_rpa_2026'); r.add_header('Content-Type','application/json'); d=json.loads(urllib.request.urlopen(r).read()); print(d)\""

# 查询任务状态
ssh administrator@192.168.0.107 "chcp 65001 >nul && python -c \"import urllib.request,json; r=urllib.request.Request('http://localhost:8088/rpa/jobs/{job_id}'); r.add_header('X-API-Key','hermes_rpa_2026'); d=json.loads(urllib.request.urlopen(r).read()); print(d)\""
```

**⚠️ 注意**: 3号机8088端口未对局域网开放（curl从Linux直连失败），必须通过SSH在3号本地调用。

## PowerShell MCP评估结论（2026-05-18）

**❌ 不推荐引入PowerShell MCP**。理由：
- MCP是本地进程间通信协议(stdio)，不是远程管理协议
- 所有成熟的PowerShell MCP server(★59 yotsuda/PowerShell.MCP, ★58 dfinke/mcp-powershell-exec)只支持本地执行
- 唯一支持远程的 frah/ssh-mcp (★0) 底层就是SSH，零改善
- 引入MCP增加2-3层间接调用，降低可观测性

**✅ 推荐优化现有SSH架构**: ControlMaster连接复用 + ServerAliveInterval keepalive + 指数退避重试

## 影刀官方文档API（爬取用）

影刀文档站是Next.js SPA，内容通过以下API链获取（全部免认证）：

```
# 1. 获取完整目录树（3439个文档节点）
GET https://api.yingdao.com/api/noauth/v1/yddoc/menus/getMenuTreeByBrandCode?brandCode=rpa&languageCode=zh-CN

# 2. 获取单个文档的OSS内容路径
GET https://api.yingdao.com/api/noauth/v1/yddoc/menus/{menuId}/contents
# 返回: {"data": {"content": "/yddoc/rpa_zh-CN/doc/{menuId}"}}

# 3. 从OSS CDN获取实际文档内容（JSON格式）
GET https://xybot-oss-cdn.yingdao.com/yddoc/rpa_zh-CN/doc/{menuId}
# 返回: {"type": "doc", "content": [{Tiptap JSON节点...}]}
```

**爬取脚本**: `/home/simon/shadowbot_docs/crawl_docs.py` — 批量爬取并转为Markdown
**状态数据库**: `/home/simon/shadowbot_docs/crawl_state.db`
**原始JSON**: `/home/simon/shadowbot_docs/raw/{menuId}.json`
**转换后MD**: `/home/simon/shadowbot_docs/raw/{menuId}.md`

## 历史决策记录

- **2026-05-10**: 放弃影刀（平台绑定、未安装、无录像文件）
- **2026-05-17**: 重新启用影刀（AI控制浏览器准确率低/成本高，RPA确定性操作更适合电商，业内共识）
- **2026-05-18**: 社区版控制方案确定 — URI协议+SSH方案验证通过；发现官方MCP Server和rpa-gateway-yingdao；爬取官方文档3417篇(3411成功导入BookStack#1641)；部署rpa-gateway在3号机(端口8088)；7个机器人注册完成；端到端验证：rpa-gateway API调用成功→影刀启动→但Chrome Default profile缺Secure Preferences导致exitCode=-1
