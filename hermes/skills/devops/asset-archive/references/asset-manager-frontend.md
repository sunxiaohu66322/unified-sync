# 资产管理器 Web UI 实现要点

## API 端点

```
http://127.0.0.1:8090/api/scan-result          # 扫描资产列表（支持 category/host/search 分页）
http://127.0.0.1:8090/api/scan-result/stats     # 统计
http://127.0.0.1:8090/api/scan-result/categories # 分类及数量
http://127.0.0.1:8090/api/knowledge-archive/{id} # 项目存档详情（MD内容）
http://127.0.0.1:8090/api/assets/{id}            # 资产详情
```

## scan_result 数据结构

各分类数据结构不一致，编写前端渲染函数时必须分别处理：

### 项目 / 开源程序
```json
{
  "category": "项目",
  "cn_name": "Claude配置",           // 中文名
  "description": "Claude Code的...",  // 说明
  "entries": ["file1", "file2"],
  "has_git": false,
  "host": "windows",
  "language": "JavaScript",
  "name": ".claude",                 // 英文名（路径片段）
  "path": "D:\\SimonApp\\.claude",
  "readme_preview": ""
}
```

### 程序（注册表扫描）
```json
{
  "category": "程序",
  "host": "windows",
  "install_date": "20260103",
  "install_location": "C:\\Program Files\\7-Zip\\",
  "name": "7-Zip 26.01 (x64)",
  "publisher": "Igor Pavlov",
  "source": "registry",
  "version": "26.01"
}
```
⚠️ 程序数据**没有** `cn_name` / `description` / `path` 字段！只有 `install_location`。

### 开源程序（目录扫描）
```json
{
  "category": "开源程序",
  "cn_name": "代理浏览器",
  "description": "为AI代理提供...",
  "entries": [".git", "README.md", ...],
  "entry_type": "Node.js",
  "has_git": true,
  "host": "windows",
  "name": "agent-browser",
  "path": "D:\\SimonApp\\agent-browser",
  "readme_preview": "# agent-browser\n\nHeadless browser..."
}
```

### 硬件（手工录入）
```json
{
  "category": "硬件",
  "cn_name": "3号Windows - Supermicro X10DAL-i/2xE5-2667v3/64GB/RTX2060",
  "description": "3号Windows工作站，Supermicro X10DAL-i双路主板...",
  "detail_file": "A0292.md",         // 指向详情MD文件
  "host": "windows",
  "id": "A0292",
  "name": "3号Windows工作站",
  "tags": ["hardware", "xeon", ...]
}
```
⚠️ 硬件的完整信息在 `详情/{detail_file}` 中，前端详情面板应该能用 `detail_file` 加载完整MD内容。

---

## 已踩坑：URLSearchParams null 值序列化

**文件**: `web/static/index.html` — `loadItems()`

**现象**: 默认"全部"分类下资产列表显示"没有找到资产"，但 API 直接调用返回正确数据。

**根因**: 
```javascript
// 错误写法
const params = new URLSearchParams({
  page: state.page, per_page: state.perPage,
  ...state.filter   // { category: null, host: null }
});
// URLSearchParams 把 null 转成字符串 "null"
// → GET /api/scan-result?category=null → 后端查不到分类 → 返回空
```

**正确写法**:
```javascript
const params = new URLSearchParams({
  page: state.page, per_page: state.perPage
});
if (state.filter.category) params.set('category', state.filter.category);
if (state.filter.host) params.set('host', state.filter.host);
if (state.search) params.set('search', state.search);
```

---

## 详情面板架构：类型分派

文件: `web/static/index.html`

所有资产卡片共享同一 `onclick="cardClick(event, this)"` 事件，通过 `data-card` 属性存储完整 JSON，延时 250ms 区分单击和双击：

```javascript
function cardClick(event, el) {
  if (clickTimer) { clearTimeout(clickTimer); clickTimer = null; return; }
  clickTimer = setTimeout(() => {
    const a = JSON.parse(el.getAttribute('data-card'));
    if (a.category === '项目存档') openArchive(a.id);
    else if (a.category === '程序' || a.category === '开源程序') openProgramDetail(a);
    else if (a.category === '硬件') openHardwareDetail(a);
    else if (a.path) openGenericDetail(a);
  }, 250);
}
```

**类型处理器**:
- `openArchive(id)` — 调用 `/api/knowledge-archive/{id}` 获取 MD 内容，Markdown 渲染
- `openProgramDetail(a)` — 显示中文名/英文名/说明/版本/安装路径（`install_location`）
- `openHardwareDetail(a)` — 显示描述 + `detail_file` 路径
- `openGenericDetail(a)` — 通用面板，显示路径

**项目存档详情面板** 使用右侧滑出 600px 面板（`.detail-panel` CSS class），其他类型详情也复用同一 DOM 结构。

---

## 双击复制剪贴板

```javascript
function cardDblClick(event, el) {
  if (clickTimer) { clearTimeout(clickTimer); clickTimer = null; }
  const a = JSON.parse(el.getAttribute('data-card'));
  // 构建可读文本
  const lines = [
    `名称: ${a.cn_name || a.name}`,
    a.cn_name !== a.name ? `英文名: ${a.name}` : null,
    a.description ? `说明: ${a.description}` : null,
    `主机: ${a.host === 'linux' ? 'Linux' : 'Windows'}`,
    (a.path || a.install_location) ? `路径: ${a.path || a.install_location}` : null,
    a.version ? `版本: ${a.version}` : null,
    a.publisher ? `发布者: ${a.publisher}` : null,
    a.size_kb ? `大小: ${a.size_kb > 1024 ? (a.size_kb/1024).toFixed(1)+'MB' : a.size_kb+'KB'}` : null,
    `分类: ${a.category}`
  ].filter(Boolean).join('\n');

  navigator.clipboard.writeText(lines).then(() => {
    // toast 提示
    const toast = document.createElement('div');
    toast.style.cssText = 'position:fixed;top:20px;left:50%;transform:translateX(-50%);background:#00b894;color:white;padding:8px 20px;border-radius:8px;font-size:14px;z-index:9999;animation:fadeInOut 1.5s forwards';
    toast.textContent = '✓ 已复制到剪贴板';
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 1500);
  });
}
```

需要配合 CSS 动画:
```css
@keyframes fadeInOut { 
  0% { opacity:0; transform:translateX(-50%) translateY(-10px); } 
  20% { opacity:1; transform:translateX(-50%) translateY(0); } 
  80% { opacity:1; } 
  100% { opacity:0; } 
}
```

**关键**: `clickTimer` 在 `cardDblClick` 中必须先 `clearTimeout` 并置 null，否则单击延时回调仍会触发。

---

## 卡片渲染要点

```javascript
function renderCard(a) {
  const isArchive = a.category === '项目存档';
  const isProgram = a.category === '程序' || a.category === '开源程序';
  const isHardware = a.category === '硬件';
  
  // 用 data-card 存完整对象（避免 re-serialize）
  const cardData = JSON.stringify(a).replace(/"/g,'&quot;');
  
  return `<div class="asset-card" data-card='${cardData}' 
    onclick="cardClick(event, this)" 
    ondblclick="cardDblClick(event, this)"
    onmouseenter="showHover(event, ...)" onmouseleave="hideHover()">
    <div class="name">${icon} ${cnName}</div>
    ...
  </div>`;
}
```

**图标约定**:
- 项目存档: 🏛️
- 程序/开源程序: 💿
- 硬件: 🖥️
- 其他: 默认无图标

**描述截断**: `substring(0, 80)` 比 60 更实用，程序名称本身就较长。

---

## 硬件 detail_file 集成（未完成）

硬件资产已有 `detail_file: "A0292.md"` 字段，但当前 `openHardwareDetail()` 只显示 `description` 文本，没有加载完整 MD 内容。改进方向：

```javascript
async function openHardwareDetail(a) {
  if (a.detail_file) {
    // 加载完整 MD 内容
    const res = await fetch(`/api/knowledge-archive/${a.detail_file.replace('.md','')}`);
    const data = await res.json();
    document.getElementById('dpContent').innerHTML = renderMarkdown(data.content);
  } else {
    openGenericDetail(a); // fallback
  }
}
```

---

## 前端调试技巧

```javascript
// 在浏览器控制台快速测试 API
fetch('/api/scan-result?category=硬件&per_page=5')
  .then(r => r.json())
  .then(d => console.log(d.items))

// 测试卡片点击
cardClick({clientX:0,clientY:0,currentTarget:document.querySelector('.asset-card')}, document.querySelector('.asset-card'))

// 检查 state
JSON.parse(JSON.stringify(state))
```
