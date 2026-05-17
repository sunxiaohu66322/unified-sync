# 双引擎 MCP 自动化总线 — 详细设计

## 决策背景 (2026-05-10)

主人提出Gemini的双引擎MCP自动化总线方案，要求：
1. 放弃影刀（商业RPA，平台绑定，3号未安装，无录像文件）
2. 用Playwright+BrowserClaw做主引擎（DOM驱动，90%场景）
3. 用Ui.Vision做副引擎（视觉锚定，10%场景）
4. 所有录制动作封装为MCP Tool，主人下指令→我自动执行
5. 短期目标：上架商品、提取数据等高频操作先录制自动化

## 环境盘点 (2026-05-10)

### 1号Linux (192.168.0.194)
- Playwright v1.58.0
- Node v23.11.1, npm 10.9.2
- BrowserClaw v0.19.0 (npm global)
- Scrapling v0.4.7 (/mnt/hdd/projects/scrapling-venv)
- Chrome VNC桌面 + CDP 9222
- Python 3.12.3

### 3号Windows (192.168.0.107)
- Playwright v1.58.0
- Node v25.2.1, npm 11.6.2
- BrowserClaw v0.19.0 (npm global)
- Chrome + Edge 已安装
- Python 3.11.9
- 12店User Data: C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\shop_01~12
- 已部署脚本: browserclaw_bridge.py/js, cookie_keeper.py, shop_browser_manager.py, douyin_shop_client.py

### 影刀状态
- 3号Windows: 未安装（搜索Program Files/AppData/注册表/D盘/G盘全无）
- G:\InspirationRecorder: 目录存在但为空
- 无录像文件可提取复用
- 结论: 影刀废弃

## 架构设计

### MCP Server设计

```python
# 核心MCP Server结构（Python，部署在1号Linux）
from mcp.server import Server

server = Server("doudian-rpa")

# 轨一工具（DOM驱动）
@server.tool("doudian_login")
async def login(shop_key: str) -> dict:
    """登录指定抖店，返回登录状态"""
    # 调用cookie_keeper.py

@server.tool("doudian_upload_item")  
async def upload_item(shop_key: str, sku_data: dict) -> dict:
    """上架商品到指定店铺"""
    # 调用录制好的playwright脚本

@server.tool("doudian_extract_data")
async def extract_data(shop_key: str, data_type: str) -> dict:
    """从店铺提取数据（订单/商品/违规等）"""
    # 调用录制好的playwright脚本

# 轨二工具（视觉驱动）
@server.tool("doudian_uivision_macro")
async def run_uivision_macro(macro_name: str, variables: dict) -> dict:
    """执行Ui.Vision录制的视觉宏"""
    # ssh到3号执行 ui.vision.exe -macro "XXX" -var "key=value"
```

### 录制→参数化→注册 流程

1. **录制**: `playwright codegen https://fxg.jinritemai.com/...` → 主人手动操作 → 导出Python
2. **参数化**: 把硬编码的SKU/价格/标题改成函数参数
3. **注册**: 在MCP Server中用@server.tool装饰器注册
4. **测试**: 用MCP Client调用验证
5. **部署**: 加入Hermes config.yaml的mcp_servers

### Cookie保活

- 频率: 每48小时（Cookie约3天过期）
- 方式: cookie_keeper.py cron模式
- 1号Linux: `python3 /home/simon/doudian/cookie_keeper.py cron 12`
- 3号Windows: schtasks定时

## 知识库现状

### 抖店知识库 (doudian_v3)
- ChromaDB: 13,400条向量
- 源文档: 规则中心419篇 + 功能中心1131篇 + 课程中心566篇 + Tips 1篇
- 嵌入模型: text2vec-base-chinese (768维)

### 影刀知识库
- 不存在，已废弃

### Obsidian知识库 (kb_obsidian)
- ChromaDB: 15,850条
- 嵌入模型: 1024维（与抖店不同！query时维度不匹配）
- 影刀相关: 4个手写笔记（14 chunks），在同步状态中但ChromaDB where_document搜不到中文

## 踩坑记录

1. **ChromaDB where_document $contains 中文不可靠** — 搜"影刀"返回0条，但数据确实存在
2. **ChromaDB metadata where $contains 中文也不可靠** — where={"title": {"$contains": "影刀"}} 返回0条
3. **obsidian_sync_state.json结构** — 顶层key是"files"，不是直接dict
4. **kb_obsidian embedding维度1024** — 用384维query报错"expecting 1024, got 384"
5. **RPA_Development_KB.md是垃圾** — 301 chunks全是"[LLM处理结果] 这是关于...的原始抓取内容"占位符
