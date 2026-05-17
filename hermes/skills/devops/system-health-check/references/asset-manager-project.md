# 鸿蒙资产管理器项目参考

## 项目概况

鸿蒙资产管理器 v3.0+ — 管理两台主机上的项目、文档、工具(Skills)、程序、开源程序、知识存档等资产。

## 位置

| 节点 | 路径 | 说明 |
|------|------|------|
| 3号Windows | `D:\SimonApp\core\资产管理\` | 主实例，NSSM服务运行 |
| 1号Linux | `/home/simon/asset-manager/资产管理/` | 本地副本，systemd服务运行 |

## 架构

```
资产管理/
├── 资产管理器.py              # CLI入口（661行）
├── core/
│   ├── models.py              # AssetManager类 — CRUD + search/filter/export
│   │                          #   CATEGORIES含"知识存档"和"知识库"
│   ├── classifier.py          # AssetClassifier — 在线/离线双模式智能分类
│   ├── scanner.py             # AssetScanner — 旧版目录扫描（仅一级）
│   ├── health.py              # HealthChecker
│   └── stats.py               # AssetStats
├── web/
│   ├── app.py                 # Flask Web UI（端口8090）
│   │                          #   API: scan-result, knowledge-archive, skills, assets
│   │                          #   load_scan_result()自动合并资产登记.json中知识存档
│   └── static/index.html      # 前端 — 分类侧栏+卡片hover浮动+详情面板+搜索+分页
├── 详情/                      # 知识存档详情文件（Markdown）
│   ├── A0289.md               # win-tools MCP Server v3 — WinRM直连改造
│   └── A0290.md               # 资产管理器扫描体系 v2.0 — 脚本扫描+AI归纳
├── scan_step1_projects.py     # Windows项目扫描（D:\SimonApp下有代码特征的目录）
├── scan_step2_docs.py         # Windows文档扫描（>20KB MD，排除系统/自动生成）
├── scan_step3_programs.py     # Windows已安装程序扫描（注册表+Program Files+开始菜单）
├── scan_step4_opensource.py   # Windows开源程序扫描（GitHub下载、有.git、不在开始菜单）
├── scan_linux.py              # Linux端全部扫描（项目/文档/dpkg程序/开源程序）
├── scan_ai_summarize.py       # AI归纳脚本 — DeepSeek API批量生成中文名+用途描述
├── scan_v2.py                 # 旧版一体化扫描（已废弃，SSH超时）
├── scan_result.json           # 扫描结果数据（AI归纳后）+ 知识存档数据
├── 资产登记.json               # 旧版资产数据（含知识存档条目）
└── UPGRADE_PLAN.md            # v3.0升级方案
```

## 核心设计原则

**脚本扫描 + AI只做知识归纳** — 主人明确要求：
- 扫描必须用脚本，不能用AI遍历文件系统（token成本不可接受）
- AI只参与归纳环节（给项目起中文名、写用途描述）
- 归纳用DeepSeek API（便宜快速），批量发送减少调用次数

## 知识存档系统

### 概念

"知识存档"是与AI联合调教完成的技能/工具/改造成果的完整记录。核心价值：**即使源文件被删，也能根据存档快速重建**。

与"知识库"的区别：
- **知识库**：爬取的第三方资料（抖店规则等）
- **知识存档**：自己调教出来的成果，含完整前因后果+源码+重建清单

### 详情文件格式（8章节）

```markdown
# {项目名称}

**分类**: 知识存档  |  **主机**: {linux/windows}  |  **状态**: active
**路径**: `{核心文件路径}`
**关联文件**: ...

## 一、项目背景与痛点
## 二、解决方案（架构图+方案对比表）
## 三、配置步骤（可复制执行的命令）
## 四、完整源码（全文，不是片段！）
## 五、工具/API说明（表格）
## 六、重建清单（灾难恢复，6步内可恢复）
## 七、踩坑记录（现象→原因→解决）
## 八、版本历史
```

### 归档流程

1. 收集信息（名称、路径、主机、标签）
2. 撰写详情文件 → `/home/simon/asset-manager/资产管理/详情/{ID}.md`
3. API注册 → `POST /api/assets` (category="知识存档")
4. 验证 → `GET /api/knowledge-archive/{ID}`
5. 同步3号Windows → scp详情文件+资产登记.json

### 已归档资产

| ID | 名称 | 详情字符数 | 内容 |
|----|------|-----------|------|
| A0289 | win-tools MCP Server v3 | 17,196 | WinRM直连改造，5大痛点+完整server.py源码+重建清单 |
| A0290 | 资产管理器扫描体系 v2.0 | 7,875 | 6个扫描脚本+AI归纳+过滤策略+前端改造+重建清单 |

## 扫描脚本体系

### 分步扫描（Windows 3号）

由于SSH执行长时间命令会超时，必须拆分为4个独立脚本：

1. **scan_step1_projects.py** — 扫描D:\SimonApp下有代码特征的目录
   - 特征文件：package.json, requirements.txt, pyproject.toml, Cargo.toml, go.mod, Makefile, CMakeLists.txt, setup.py, .git, README.md, __init__.py, Dockerfile
   - 输出：scan_projects.json
   - 结果：34个项目

2. **scan_step2_docs.py** — 扫描有价值的MD文档
   - 范围：D:\SimonApp
   - 过滤：>20KB，排除CHANGELOG/FAQ/CONTRIBUTING/LICENSE/SECURITY/系统自动生成
   - 排除目录：node_modules, __pycache__, .git, .venv, .cache, .npm等
   - 输出：scan_docs.json
   - 结果：24个文档

3. **scan_step3_programs.py** — 扫描已安装程序
   - 来源：注册表(HKLM+HKCU Uninstall) + Program Files + 开始菜单
   - 输出：scan_programs.json
   - 结果：294个（过滤后158个）

4. **scan_step4_opensource.py** — 扫描GitHub下载的开源程序
   - 特征：有.git目录 + 有可执行入口(main.py/app.py/bin/等) + 不在开始菜单
   - 输出：scan_opensource.json
   - 结果：20个

### Linux扫描（1号本地）

**scan_linux.py** — 一次性扫描全部4类：
- 项目：/home/simon/下有代码特征的目录（10个）
- 文档：>20KB的MD文件（41个）
- 程序：dpkg --get-selections + pip list --format=json + 手动安装检测（734个过滤后）
- 开源程序：有.git + 可执行入口（5个）

### AI归纳

**scan_ai_summarize.py** — 读取scan_*.json，批量调用DeepSeek API：
- API：`https://api.deepseek.com/chat/completions`
- Key：`sk-c50990bd4d7a451bb3505e32d7d1ee66`（在~/.hermes/secrets.env）
- Model：deepseek-chat
- 批量发送：每批5-10个项目，一次API调用归纳多个
- 输出字段：cn_name（中文名）, en_name（英文名）, description（用途描述）
- 程序过滤：内置skip_prefixes过滤系统包/lib/Microsoft运行时/Python子组件
- 输出：scan_result.json

### scan_result.json 数据结构

```json
{
  "windows": {
    "项目": [{"name": "...", "path": "...", "cn_name": "...", "en_name": "...", "description": "...", "language": "...", "has_git": true, "has_readme": true}],
    "文档": [{"name": "...", "path": "...", "size_kb": 42.5, "description": "...", "first_line": "..."}],
    "程序": [{"name": "...", "version": "...", "publisher": "...", "install_date": "...", "source": "registry|program_files|start_menu"}],
    "开源程序": [{"name": "...", "path": "...", "cn_name": "...", "description": "...", "entry_type": "...", "has_git": true}]
  },
  "linux": { /* 同结构 */ }
}
```

知识存档数据由后端`load_scan_result()`自动从资产登记.json中提取并合并。

## Web API端点

| 端点 | 说明 |
|------|------|
| `GET /` | 前端页面 |
| `GET /api/scan-result?category=项目&host=windows&page=1&per_page=20` | 分页查询扫描结果 |
| `GET /api/scan-result/stats` | 统计数据（分类数+主机数+总数） |
| `GET /api/scan-result/categories` | 各分类数量统计 |
| `GET /api/knowledge-archive/{ID}` | 获取知识存档详情（Markdown内容） |
| `GET /api/skills` | Hermes Skills列表（83个） |
| `GET /api/assets?search=xxx` | 搜索资产 |
| `GET /api/assets/{ID}` | 单个资产详情 |
| `POST /api/assets` | 添加资产 |
| `GET /api/stats` | 旧版资产统计 |
| `GET /list` | 旧版资产列表 |

## 前端功能

- 侧栏分类：项目/文档/工具(Skills)/程序/开源程序/知识存档/配置/服务/数据/知识库
- 主机切换：Windows/Linux
- 卡片hover浮动卡片：显示中文名、英文名、用途描述
- 知识存档卡片点击：右侧滑出600px详情面板，Markdown渲染完整前因后果+源码
- 搜索功能
- 分页

## 服务状态

- **1号Linux**: systemd服务 `asset-manager-web.service`，开机自启，挂了3秒自动重启
  - `sudo systemctl start/stop/restart asset-manager-web`
  - `sudo systemctl status asset-manager-web`
- **3号Windows**: NSSM服务 AssetManagerWeb
  - `nssm restart AssetManagerWeb`
- **端口**: 8090
- **健康检查**: `/health`路由未实现（404），用首页`curl http://127.0.0.1:8090/`检查

## 已知陷阱

### 服务挂掉后无法访问
- **问题**: 1号Linux上手动启动的python3进程不保活，机器重启或进程崩溃后8090不可达
- **解决**: 已注册systemd服务asset-manager-web，Restart=always + RestartSec=3
- **验证**: `systemctl status asset-manager-web`

### SSH执行扫描脚本超时
- **问题**: SSH执行scan_v2.py（一体化扫描）5分钟超时
- **解决**: 拆分为scan_step1-4独立脚本，每个<30秒完成
- **模式**: 先SCP脚本到3号，再SSH执行

### Windows中文路径编码
- **问题**: SSH执行`python D:\SimonApp\core\资产管理\scan_v2.py`可能因中文路径找不到文件
- **解决**: 确认SCP传输后文件确实存在（`dir`验证），用完整路径执行

### 程序过滤不彻底
- **问题**: dpkg系统包太多（2081个），注册表含Microsoft运行时
- **解决**: scan_ai_summarize.py内置skip_prefixes过滤（200+条规则）
- **遗留**: Linux仍有734个，需进一步精调

### DeepSeek API调用
- **Key位置**: ~/.hermes/secrets.env 中 DEEPSEEK_API_KEY
- **注意**: 环境变量中无DEEPSEEK_API_KEY，需从secrets.env读取或硬编码

### curl中文分类查询
- **问题**: curl直接传中文category参数不编码会返回0条
- **解决**: URL编码中文，如 `curl "http://127.0.0.1:8090/api/scan-result?category=%E7%9F%A5%E8%AF%86%E5%AD%98%E6%A1%A3"`

## 常用操作

```bash
# 1号：重启Web服务（systemd）
sudo systemctl restart asset-manager-web

# 3号：重启服务
ssh -i ~/.ssh/id_ed25519_simon Administrator@192.168.0.107 "nssm restart AssetManagerWeb"

# 3号：运行扫描（分步）
scp -i ~/.ssh/id_ed25519_simon scan_step1_projects.py Administrator@192.168.0.107:"D:/SimonApp/core/资产管理/"
ssh -i ~/.ssh/id_ed25519_simon Administrator@192.168.0.107 "python D:\SimonApp\core\资产管理\scan_step1_projects.py"

# 3号：拉回扫描结果
scp -i ~/.ssh/id_ed25519_simon Administrator@192.168.0.107:"D:/SimonApp/core/资产管理/scan_projects.json" .

# 1号：运行Linux扫描
cd /home/simon/asset-manager/资产管理 && python3 scan_linux.py

# 1号：运行AI归纳（读取所有scan_*.json，输出scan_result.json）
cd /home/simon/asset-manager/资产管理 && python3 scan_ai_summarize.py

# 1号：测试API
curl -s http://127.0.0.1:8090/api/scan-result/stats
curl -s "http://127.0.0.1:8090/api/scan-result?category=项目&per_page=5"

# 查看知识存档
curl -s "http://127.0.0.1:8090/api/scan-result?category=%E7%9F%A5%E8%AF%86%E5%AD%98%E6%A1%A3"
curl -s "http://127.0.0.1:8090/api/knowledge-archive/A0289" | python3 -c "import sys,json; print(json.load(sys.stdin)['content'][:200])"

# 同步到3号Windows
scp -i ~/.ssh/id_ed25519_simon \
  /home/simon/asset-manager/资产管理/资产登记.json \
  /home/simon/asset-manager/资产管理/详情/{ID}.md \
  Administrator@192.168.0.107:"D:/SimonApp/core/资产管理/"
```
