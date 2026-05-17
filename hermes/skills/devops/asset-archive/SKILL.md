---
name: asset-archive
description: 将已完成的技能/项目/改造归档到资产管理器，生成项目存档资产。包含完整前因后果、源码、配置步骤、踩坑记录、灾难恢复清单，确保删除后可快速重建。
trigger: 资产归档, 项目存档, 归档到资产管理器, 记录到资产, archive
---

# 资产归档技能

将已完成的技能/项目/改造成果归档到资产管理器(http://192.168.0.194:8090)，生成"项目存档"类型资产。

## 适用场景

- 与AI联合调教完成的技能/工具/改造 → **项目存档**
- 完整的项目（语音识别、爬虫等） → **项目存档**
- 花了较长时间排查和解决的复杂问题 → **项目存档**
- 代码不能随便丢失的项目 → **项目存档**
- 需要保留前因后果的知识成果 → **项目存档**

## 统一归档格式（8章节模板）

所有项目统一使用8章节模板，不再区分"知识归档"和"项目归档"。

详情文件8个章节：
1. **项目背景与痛点** — 为什么做、痛点列表（表格）
2. **解决方案** — 架构图（ASCII）、方案对比（表格）
3. **配置步骤** — 完整命令、依赖、防火墙/权限
4. **完整源码** — 核心代码全文（不是片段！），大文件存到`详情/{ID}_src/`
5. **工具/API说明** — 每个工具用途和示例（表格）
6. **重建清单** — 删除后从零恢复的步骤+验证方法
7. **踩坑记录** — 每个坑的现象、原因、解决方法
8. **版本历史** — 创建时间、版本号、作者

## 归档流程

### Step 1: 收集信息

向主人确认或自行收集：
- **项目名称**: 简洁明了
- **核心文件路径**: 主要代码/配置文件位置
- **所属主机**: linux / windows
- **标签**: 技术关键词（如 winrm, mcp, python）

### Step 2: 撰写详情文件 + 源码包

在 `/home/simon/asset-manager/资产管理/详情/` 下创建 `{ID}.md`

同时在 `详情/{ID}_src/` 目录下存所有完整源码文件（多文件项目必须全部存）。

**统一模板（8章节）**：
```markdown
# {项目名称}

**分类**: 项目存档  |  **主机**: {linux/windows}  |  **状态**: active
**路径**: `{核心文件路径}`
**关联文件**:
- 文件1路径
- 文件2路径
6. **归档后必须去重**：删除扫描结果中与项目存档重复的条目（Step 6）

---

### 7. plugin类资产归档必须验证plugin.yaml存在

**现象**: 归档luban-guard v3.1时，`hermes plugins list`显示enabled，但拦截不生效。原因是plugin目录只有`__init__.py`，缺少`plugin.yaml`元数据文件。

**原因**: Hermes加载plugin但不注册hook时不会报错——plugin加载成功但hook静默失效。

**受影响资产**: 任何包含Hermes plugin的项目存档（如luban-guard、course-correct、phoenix-full）。

**归档检查清单**（plugin类资产）:
```bash
# 1. 检查plugin.yaml是否存在
cat ~/.hermes/hermes-agent/plugins/{plugin-name}/plugin.yaml

# 2. 检查hook类型是否正确注册
grep "hooks:" ~/.hermes/hermes-agent/plugins/{plugin-name}/plugin.yaml

# 3. 验证plugin实际加载了hook（用execute_code测试拦截）
python3 -c "
import sys, importlib.util
p = '/home/simon/.hermes/hermes-agent/plugins/{plugin-name}/__init__.py'
spec = importlib.util.spec_from_file_location('test', p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
print('on_pre_tool_call' in dir(m) or 'hook' in str(dir(m)))
"

# 4. 用真实拦截测试
# 创建测试.py文件，尝试用patch修改，应该被block
```

**plugin.yaml标准格式**:
```yaml
name: {plugin-name}
version: "x.y"
description: 插件描述
entry: __init__.py
author: 作者
hooks:
  - pre_tool_call   # 或 pre_llm_call / post_api_request 等
min_hermes_version: "1.0"
```

---

### 8. API PATCH vs PUT：资产更新要用PUT

**现象**: `curl -X PATCH http://.../api/assets/A0297` 返回空响应（HTTP 200但无body），资产描述未更新。

**原因**: 资产管理器后端只实现了PUT方法更新资产，PATCH未实现。

**解决**: 用PUT替代PATCH：
```bash
curl -X PUT "http://192.168.0.194:8090/api/assets/A0297" \
  -H 'Content-Type: application/json' \
  -d '{"name": "新名称", "description": "新描述", ...}'
```

**验证**: API返回完整JSON body（含updated字段）表示成功。

---

## 一、项目背景与痛点
## 二、解决方案
## 三、配置步骤（如需重建）
## 四、完整源码
## 五、工具/API说明
## 六、重建清单（灾难恢复）
## 七、踩坑记录
## 八、版本历史
```

**源码包要求**：
- 将项目所有源码文件复制到 `详情/{ID}_src/` 目录
- MD中至少内联关键函数（50-200行），完整文件在 `_src/` 目录
- 包含 `README.md` 说明重建步骤

### Step 3: 通过API添加资产

```bash
curl -X POST http://192.168.0.194:8090/api/assets \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "{项目名称}",
    "category": "项目存档",
    "description": "{一句话描述，含关键痛点}",
    "path": "{核心文件路径}",
    "host": "{linux/windows}",
    "tags": ["{tag1}", "{tag2}"],
    "source": "manual",
    "detail_file": "{ID}.md",
    "status": "active"
  }'
```

API返回的ID就是详情文件的ID，两者必须对应。

### Step 4: 验证

```bash
# 检查资产存在
curl http://192.168.0.194:8090/api/assets/{ID}

# 检查详情文件
wc -l /home/simon/asset-manager/资产管理/详情/{ID}.md

# 检查源码包
ls -la /home/simon/asset-manager/资产管理/详情/{ID}_src/
```

### Step 5: 同步到3号Windows（重要！）

归档完成后必须同步到3号Windows。**注意：scp -r 目录通配符对Windows路径不兼容，会静默失败！**

**正确方式 — 逐文件scp**：
```bash
# MD文件
scp /home/simon/asset-manager/资产管理/详情/{ID}.md \
  Administrator@192.168.0.107:"D:/SimonApp/core/资产管理/详情/{ID}.md"

# 源码包：先建目录，再逐文件scp
ssh Administrator@192.168.0.107 "mkdir D:\SimonApp\core\资产管理\详情\{ID}_src 2>nul"
for f in /home/simon/asset-manager/资产管理/详情/{ID}_src/*; do
  scp "$f" "Administrator@192.168.0.107:D:/SimonApp/core/资产管理/详情/{ID}_src/"
done

# 资产登记
scp /home/simon/asset-manager/资产管理/资产登记.json \
  Administrator@192.168.0.107:"D:/SimonApp/core/资产管理/资产登记.json"
```

**错误方式（会失败）**：
```bash
# ✗ scp -r dir/* 通配符+Windows反斜杠路径不兼容
scp -r /home/simon/asset-manager/资产管理/详情/{ID}_src/* \
  Administrator@192.168.0.107:"D:\SimonApp\core\资产管理\详情\{ID}_src\"
```

**替代方式 — 打包后scp单文件**：
```bash
cd /home/simon/asset-manager/资产管理/详情
tar czf {ID}_src.tar.gz {ID}_src/
scp {ID}_src.tar.gz Administrator@192.168.0.107:"D:/SimonApp/core/资产管理/详情/"
# Windows端解压需要7z或手动
```

### 补充归档：检查已有存档完整性

```bash
# 检查哪些项目存档缺源码包
for id in $(curl -s 'http://127.0.0.1:8090/api/assets?category=项目存档&per_page=100' | python3 -c "import sys,json; [print(a['id']) for a in json.load(sys.stdin)['assets']]"); do
    if [ -d "/home/simon/asset-manager/资产管理/详情/${id}_src/" ]; then
        echo "$id: 有源码包 ($(ls /home/simon/asset-manager/资产管理/详情/${id}_src/ | wc -l) 个文件)"
    else
        echo "$id: 缺源码包！"
    fi
done
```

## 关键原则

1. **源码必须完整** — 不是片段，是全文。删了能直接复制重建。**所有源码必须存两份**：
   - 在详情MD文件中用代码块内联核心代码（<200行）
   - 在`详情/{ID}_src/`目录下存完整源码文件（多文件项目必须全部存）
   - MD文件中的代码块要够完整，单独复制就能运行
2. **前因后果必须写** — 为什么做、怎么做、踩了什么坑
3. **重建清单必须可操作** — 按步骤执行就能恢复，不能只说"从备份恢复"
4. **踩坑记录不能省** — 避免下次再踩同样的坑
5. **分类固定为"项目存档"** — 与扫描发现的资产区分
6. **所有项目都用项目存档格式** — 不区分"知识归档"和"项目归档"，统一用8章节模板
7. **前端标签不可点击** — 详情面板里的标签（.tag span）是纯展示，`cursor: default`，不要绑onclick事件
8. **Linux项目必须记录venv路径** — 1号Linux系统Python受PEP 668保护，项目必须用venv隔离。重建清单和详情文件中必须包含venv创建步骤和venv路径。路径格式：`/mnt/hdd/projects/{name}-venv`

## 服务代理模式（UI嵌入型归档）

某些外部服务（如端口管理器）有独立的Web UI和数据源，但希望纳入资产管理器的**统一卡片界面**进行展示。这种情况不需要把数据存在资产登记.json中，而是通过**代理API**转发外部数据源。

### 何时用此模式

- 外部服务已有自己的数据存储（ports.json、SQLite等）
- 外部服务已有自己的Web UI（不想重复造轮子）
- 只想在资产管理器中**统一展示**（卡片视图+单击详情/双击复制）
- 外部服务数据是**实时动态**的，不适合静态归档

### 架构模式

```
外部服务（18801端口管理器）
    ↓ HTTP API（/ports, /api/scan）
    ↓
资产管理器 Flask（/api/ports 代理端点）
    ↓ JSON API
    ↓
资产管理器 前端（index.html 卡片渲染）
```

### 实现步骤

**Step 1: 后端代理API**

在`app.py`中添加代理端点，合并外部API数据：

```python
import requests
EXTERNAL_URL = 'http://127.0.0.1:18801'

@app.route('/api/ports', methods=['GET'])
def get_ports():
    # 1. 获取注册端口列表
    reg = requests.get(f'{EXTERNAL_URL}/ports', timeout=5).json().get('registered', [])
    # 2. 获取实时扫描结果
    scan = requests.post(f'{EXTERNAL_URL}/api/scan', timeout=10).json().get('ports', [])
    # 3. 合并数据
    ports = []
    for rp in reg:
        port_num = rp['port']
        scan_info = next((p for p in scan if p.get('port') == port_num), {})
        merged = {
            'port': port_num,
            'service': rp.get('service', ''),
            'realInUse': rp.get('realInUse', scan_info.get('state') == 'LISTEN'),
            'procInfo': scan_info.get('procInfo') or rp.get('procInfo'),
            'pinned': rp.get('pinned', False),
            'protocol': scan_info.get('protocol', 'tcp').upper(),
            # ... 其他字段
        }
        ports.append(merged)
    return jsonify({'ports': ports, 'total': len(ports), ...})
```

**Step 2: 前端路由**

在`index.html`的`loadItems()`中路由到专属加载函数：

```javascript
// 如果是"端口"分类，走端口API
if (state.filter.category === '端口') {
    await loadPorts();
    return;
}
```

**Step 3: 前端渲染函数**

```javascript
// 端口卡片渲染
function renderPortCard(p) {
    const inUse = p.realInUse;
    const stateClass = p.has_error ? 'has-error' : (inUse ? 'in-use' : 'free');
    const cardData = JSON.stringify(p).replace(/"/g, '&quot;');

    return `<div class="port-card ${stateClass} ${p.pinned?'pinned':''}"
        data-port='${cardData}'
        onmouseenter="showPortHover(event, ...)"
        onmouseleave="hideHover()"
        onclick="portClick(event, this)"
        ondblclick="portDblClick(event, this)">
        <!-- 左侧状态条 + 端口号 + 服务名 + 元信息 -->
    </div>`;
}

// 单双击区分（250ms延时）
let clickTimer = null;
function portClick(event, el) {
    if (clickTimer) { clearTimeout(clickTimer); clickTimer = null; return; }
    clickTimer = setTimeout(() => {
        clickTimer = null;
        const p = JSON.parse(el.getAttribute('data-port'));
        openPortDetail(p);  // 单击：打开详情面板
    }, 250);
}
function portDblClick(event, el) {
    if (clickTimer) { clearTimeout(clickTimer); clickTimer = null; }
    const p = JSON.parse(el.getAttribute('data-port'));
    copyToClipboard(portInfoText(p));  // 双击：复制到剪贴板
}
```

**Step 4: 切换回普通分类时恢复样式**

```javascript
// loadItems()普通资产分支开头：
const grid = document.getElementById('assetGrid');
grid.className = 'asset-grid';  // 恢复网格样式
document.querySelector('.toolbar').innerHTML = `
    <input class="search-box" ...>
    <select class="btn btn-secondary" ...>
`;
// 然后渲染资产卡片...
```

**Step 5: 工具栏恢复陷阱**

`loadPorts()`替换了工具栏后，切回普通分类时必须完整恢复原来的HTML结构（搜索框+排序选择器）。如果忘记恢复，普通资产列表会显示端口工具栏的按钮。

### 踩坑记录

- **Flask视图函数递归调用陷阱**：`get_port_categories()`内部调用`get_ports()`会导致"RuntimeError: Working outside of request context"。正确做法是在同一次请求中内联合并逻辑，不要互相调用视图函数。
- **端口filter参数冲突**：`portState.filter`是前端状态，`?filter=`是URL参数，两者不要混淆。URL参数用`request.args.get('filter')`读取。
- **Node.js端点路径不是/api/**：端口管理器18801的`/ports`是根路径，不是`/api/ports`。测试时直接`curl http://127.0.0.1:18801/ports`验证。

## 参考文件

> **Support Files**:
> - `references/archive-pitfalls.md` — 已知踩坑：MD写入截断、Windows源码base64拉取、源码包完整性检查、重建验证测试
> - `references/asset-manager-frontend.md` — Web UI实现要点：scan_result各分类数据结构差异、URLSearchParams null坑（导致全部分类空白）、详情面板类型分派（archive/program/hardware/generic）、双击复制剪贴板+toast提示、硬件detail_file集成方向

### Step 6: 去重（重要！）

归档后，扫描结果中可能存在与项目存档重复的条目（同名/同路径），必须清理：

```python
# 查找重复：遍历所有资产，关键词匹配项目存档
import requests
base = 'http://127.0.0.1:8090/api/assets'
all_assets = requests.get(f'{base}?per_page=500').json()['assets']
archives = [a for a in all_assets if a['category'] == '项目存档']
scan_items = [a for a in all_assets if a.get('source') == 'scan' and a['category'] != '项目存档' and a['category'] != '硬件']

# 关键词匹配 → 标记重复 → DELETE
for item in scan_items:
    for archive in archives:
        # 名称或路径重叠即为重复
        if archive_keyword in item['name'].lower() or archive_keyword in item.get('path','').lower():
            requests.delete(f"{base}/{item['id']}")
```

**原则**：项目存档是完整归档，扫描条目只是发现记录。归档后扫描条目应删除，避免信息冗余。

## 查询已有项目存档

```bash
# 按分类筛选
curl "http://192.168.0.194:8090/api/scan-result?category=%E9%A1%B9%E7%9B%AE%E5%AD%98%E6%A1%A3"

# 搜索关键词
curl "http://192.168.0.194:8090/api/assets?search=winrm"

# 获取项目存档详情（Markdown内容）
curl "http://192.168.0.194:8090/api/knowledge-archive/{ID}"
```

## 前端交互

项目存档在Web UI中的展示：
1. **侧栏** — "🏛️ 项目存档"分类，显示数量
2. **卡片** — 带紫色"项目存档"标签，hover显示中文名/英文名/用途
3. **详情面板** — 点击卡片右侧滑出600px面板，Markdown渲染完整详情
4. **数据来源** — 后端自动从资产登记.json中提取项目存档合并到scan_result

## 服务管理

资产管理器Web服务已注册为systemd服务，开机自启+崩溃3秒自动重启：
```bash
# 1号Linux
sudo systemctl restart asset-manager-web   # 重启
sudo systemctl status asset-manager-web    # 状态

# 3号Windows
ssh -i ~/.ssh/id_ed25519_simon Administrator@192.168.0.107 "nssm restart AssetManagerWeb"
```

**健康检查**：`curl http://192.168.0.194:8090/api/hermes-context`（返回JSON即正常，/health路由未实现）

**陷阱**：之前1号Linux用`python3 web/app.py &`手动启动，进程不保活，机器重启或OOM后8090不可达。已改用systemd解决。

## 同步到3号Windows

归档完成后必须同步，详见Step 5。关键：**逐文件scp，不要用scp -r dir/** 通配符。
