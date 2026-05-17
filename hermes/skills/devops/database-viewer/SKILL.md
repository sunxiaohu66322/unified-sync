---
name: database-viewer
description: 按需启动数据库Web查看器——主人要"看数据库内容"时，启动面向人的中文数据看板（自定义HTML）或技术型Datasette（自用调试）。
trigger: 看数据库, 数据库内容, 数据库校验, 查看数据库, database viewer, browse database, 数据库端口, 查数据库
---

# 数据库Web查看器

主人要"看到数据库里面的内容进行校验"时，启动Web查看器。

## ⛔ 核心铁律：面向人 vs 面向机器

**主人看数据 = 自定义HTML看板，不是Datasette！**

主人明确纠正：Datasette那种技术界面（英文表名、字段名、SQL查询）是给程序员调试用的，**不是给自然人看的**。主人要的是：

1. **全中文** — 页面上不能出现任何英文（表名、字段名、技术术语都不行）
2. **像后台一样** — 数据展示方式参考抖店后台，但更简单：一条条列表，关键信息一目了然
3. **只看数据，不看结构** — 违规就是违规列表（店铺、原因、时间、处罚），订单就是订单列表（商品名、金额、时间），不需要知道"表结构"和"字段"
4. **按业务分类** — 违规/订单/售后/财务/经营/促销，每个分类一个页面，不要混在一起
5. **可按店铺筛选** — 12个店，点击切换
6. **数据校验用途** — 主人看这个看板就能核对采集的数据对不对，不用一个个登录后台

### ⛔ 镜像铁律：看板 = 官方后台的只读镜像

主人明确纠正："不要把简单的事情搞复杂"——看板必须**原样镜像官方后台**，不要自作主张改列名、加字段、重新分类。

**违规看板必须用官方后台的列：**
| 官方列名 | 数据库字段 | 说明 |
|----------|-----------|------|
| 违规对象 | object_name + object_id | 商品名+商品ID，hover显示ID |
| 违规编号 | ticket_id | — |
| 处罚状态 | execute_plans_json → tags[0].label | 已处罚/已撤销/暂未处罚，这是唯一真相源 |
| 违规原因 | violation_reason | — |
| 处罚方式 | execute_plans_json → title.name | 顿号连接，如"商品下架、警告" |
| 情节 | circumstances_level | 1=轻微 2=一般 3=严重 4=特别严重 |
| 违规时间 | violation_time | 格式 YYYY/MM/DD HH:MM:SS |

**处罚状态映射规则**：优先从execute_plans_json的tags提取label（已处罚/已撤销/暂未处罚），只有tags为空时才用ticket_status数字映射。不要自己发明状态名。

### 架构：API后端 + 自定义HTML前端

**首选Datasette做API，降级Flask做API（Datasette报错时）**

```
方案A（首选）: Datasette (8890) ← JSON API数据源，--cors开启跨域
方案B（降级）: Flask API (8890) ← /api/overview + /api/violations，flask-cors
HTML看板 (8891) ← python -m http.server 提供静态HTML，JS通过fetch从8890取数据
```

- API后端对主人**不可见**，纯粹是数据源
- 主人只访问8891的HTML看板
- 看板HTML用JS动态渲染，全中文，按业务分tab
- **判断逻辑**：启动Datasette后先测试`curl localhost:8890/{db}/{table}.json?_shape=array&_size=1`，如果返回500则切换Flask

### 什么时候用Datasette原界面？

只有**Hermes自己调试/排查数据问题**时才直接用Datasette。主人要看数据时，永远先做HTML看板。

## 核心原则

1. **秒级启动** — Datasette一行命令挂载SQLite做API，HTML看板用python -m http.server
2. **只读优先** — 默认只读模式，除非主人明确要改数据
3. **用完即走** — 不需要常驻，需要时启动，不需要时kill

## 中文注释（Datasette metadata — 自用调试时辅助）

主人不需要看metadata，但Hermes调试时中文注释有帮助。实现方式：Datasette的 `--metadata` 参数加载YAML文件。

```yaml
# metadata.yaml 示例（仅Hermes自用）
databases:
  mydb:
    title: "数据库名称（中文）"
    tables:
      shop_config:
        description: "店铺配置表"
        columns:
          shop_key: "店铺编号"
```

启动命令：
```bash
datasette mydb.db --metadata metadata.yaml --host 0.0.0.0 --port 8890 --cors
```

⚠️ `--cors` 必须加，否则HTML看板无法跨域取数据。

## 数据库合并（多版本归一）

主人明确要求：**只要一个版本**，不要多个db文件散落各处。

合并步骤：
1. 找出所有db文件：`find /path -name "*.db" | xargs -I{} sh -c 'echo "{}:"; sqlite3 "{}" ".tables"'`
2. 确定最新最完整的版本作为基础
3. ATTACH旧库，`INSERT OR IGNORE INTO 新表 SELECT * FROM 旧表` 补数据
4. 旧库移到 `archive/` 目录（不删，归档防万一）
5. 最终只保留一个 `*_unified.db`

## 当前已部署的查看器

| 用途 | 类型 | 端口 | 访问地址 | 状态 |
|------|------|------|----------|------|
| 抖店数据看板（主人看） | Flask API + HTML | 8890 | http://192.168.0.194:8890/ | 按需启动 |
| 抖店数据API（后端） | 同上Flask | 8890 | /api/overview, /api/violations, /api/shops | 同进程 |
| Hermes系统库 | Datasette | 8890 | 按需启动 | 和抖店API共享端口 |
| MySQL (3号Windows) | Adminer | 按需 | 未部署 | — |

**当前抖店看板架构**：Flask单进程（api_server.py）同时提供API和静态HTML，端口8890。
- `GET /` → dashboard.html
- `GET /api/overview` → 聚合统计
- `GET /api/violations` → 分页违规列表
- `GET /api/shops` → 店铺配置

## SQLite — Datasette（已安装，做API后端）

### 启动（抖店数据看板 — Flask方案）

```bash
# Flask API + HTML看板，单进程端口8890
cd /home/simon/doudian/doudian_data_collector
# 用 terminal(background=true) 启动！
python3 api_server.py
```

### 访问

- **主人看板**: http://192.168.0.194:8890/ ← 给主人这个
- **API数据**: http://192.168.0.194:8890/api/violations?page_size=20
- **店铺列表**: http://192.168.0.194:8890/api/shops

### 看板和API文件位置

- `/home/simon/doudian/doudian_data_collector/dashboard.html` — 前端看板
- `/home/simon/doudian/doudian_data_collector/api_server.py` — Flask后端
- `/home/simon/doudian/doudian_data_collector/violations.db` — 违规数据库
- `/home/simon/doudian/doudian_data_collector/shop_config.db` — 店铺配置

### 功能

- 浏览表 → 点击表名
- 搜索 → 页面内搜索框
- SQL查询 → 任意表页面点"View and edit SQL"
- 排序/过滤 → 列头点击
- 导出CSV/JSON → 页面底部链接

### 停止

```bash
pkill -f "api_server.py.*8890"
# 或精确杀
ps aux | grep "doudian_data_collector/api_server" | grep -v grep | awk '{print $2}' | xargs kill
```

### 只读模式（生产安全）

```bash
datasette {db_path} --host 0.0.0.0 --port 8890 --immutable {db_path}
```

`--immutable` 禁止所有写操作（INSERT/UPDATE/DELETE）。

## MySQL — Adminer

3号Windows上的MySQL(3306)需要用Adminer查看。

### 启动

```bash
# 1号Linux上用Docker启动Adminer
docker run -d --name adminer -p 8891:8080 --restart unless-stopped adminer
```

### 访问

- **地址**: http://192.168.0.194:8891
- **登录**: 系统=MySQL，服务器=192.168.0.107:3306，用户名/密码从主人账号信息获取

## 其他数据库路径速查

| 数据库 | 路径 | 大小 | 说明 |
|--------|------|------|------|
| doudian_unified.db | ~/doudian/doudian_data_collector/doudian_unified.db | ~1.6MB | 抖店采集统一库（19表，详见 references/doudian-unified-schema.md） |
| state.db | ~/.hermes/state.db | ~2.2GB | Hermes会话数据（sessions/messages表） |
| task_tree.db | ~/.hermes/task_trees/task_tree.db | ~94KB | 任务树节点 |
| steward.db | ~/.hermes/memory-steward/data/steward.db | ~1.9MB | Memory Steward会话状态追踪 |
| facts.json | ~/.hermes/phoenix/data/facts.json | — | L1记忆（JSON非SQL，用jq查看） |
| BookStack MySQL | Docker容器内 | — | 端口8080，已有自己的Web UI |

## ⚠️ Datasette兼容性陷阱（2026-05-14踩坑）

**Datasette可能对某些DB报 `'rows'` 错误**（HTTP 500），即使`PRAGMA integrity_check`通过、sqlite3命令行正常。
原因：Datasette内部依赖特定的row格式，某些表结构或数据触发其bug。

**降级方案：Flask API替代Datasette做后端**
```python
# api_server.py — Flask + flask-cors，端口8890
from flask import Flask, jsonify, request
from flask_cors import CORS
import sqlite3

app = Flask(__name__)
CORS(app)

@app.route("/api/overview")
def overview(): ...  # 聚合统计

@app.route("/api/violations")
def violations(): ...  # 分页列表，支持shop_id/ticket_type筛选

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8890, debug=False)
```

**判断逻辑**：先尝试Datasette启动，如果`curl localhost:8890/{db}/{table}.json?_shape=array&_size=1`返回500，立即切换Flask方案。

## 踩坑

| 坑 | 解决 |
|----|------|
| **Datasette给主人看被骂** | Datasette是技术界面，主人要的是中文看板！永远先做HTML看板给主人 |
| **自作主张改列名/加字段被骂** | 看板必须原样镜像官方后台列名，不要自己发明分类或重命名。主人说"不要把简单的事情搞复杂" |
| **店铺名对不上** | shop_config.db的店铺名必须与主人提供的12店列表完全一致，通过邮箱字段做唯一标识映射。完整映射见 references/doudian-shop-mapping.md |
| **Datasette报`'rows'`错误(HTTP 500)** | 降级到Flask API做后端，同样端口8890，前端HTML看板不变 |
| nohup启动后terminal工具报错 | 用 `terminal(background=true)` 启动后台进程 |
| Windows无法访问8890端口 | 检查iptables策略（通常是ACCEPT全放行）；检查Datasette是否绑定0.0.0.0而非127.0.0.1 |
| state.db太大(2.2GB)加载慢 | Datasette首次打开表会慢，后续有缓存；可用`?_size=50`限制行数 |
| Datasette进程意外退出 | 无systemd管理，需手动重启；如需常驻可创建systemd service |
| HTML看板跨域取数据失败 | 后端必须加 CORS（Datasette用`--cors`，Flask用`flask-cors`） |
| 看板显示英文字段名 | JS渲染时做映射：shop_key→店铺名, violation_reason→违规原因, pay_amount→金额等 |

## Datasette安装信息

- 安装方式: `pip3 install datasette`（系统Python，非venv）
- 版本: 0.65.2
- 安装日期: 2026-05-14
