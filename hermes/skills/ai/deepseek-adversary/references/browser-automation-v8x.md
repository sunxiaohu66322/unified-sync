# 浏览器自动化v8.x审查迭代 — Profile Native模式

> 来源：12个抖店登录态与浏览器管理方案 v8.0→v8.1→v8.2，2026-05-07
> 场景：替代v7.1的新方案，经历2轮DeepSeek审查，发现6个🔴致命漏洞

## 审查历程

| 轮次 | 版本 | 🔴致命 | 🟠高危 | 关键发现 |
|------|------|--------|--------|---------|
| 1 | v8.0 | 3 | 3 | storageState循环依赖；12店集中保活IP风控；集中登录设备指纹 |
| 2 | v8.1 | 3 | 3 | SingletonLock阻塞；设备指纹时间分散不解决；Profile损坏无恢复 |
| 3 | v8.2 | 0 | 0 | ✅ 修复：独立User Data目录+Profile Native+每次保活备份 |

## v8.0 第一轮发现的漏洞

### CRIT-1: storageState循环依赖（备份覆盖本源）
- **根因**：保活时导出state.json → 用state.json恢复 → 导出新state.json → 直接覆盖原文件
- **后果**：如果新state无效（如风控标志），唯一有效登录态永久丢失
- **修复**：Profile Native持久化模式

### CRIT-2: 12店集中保活导致IP级风控固定击败
- **根因**：12店每4小时轮询，全部在同一IP，抖店风控可轻易标记"机器人行为"
- **修复**：分散到24小时随机窗口，每店间隔5-30分钟

### CRIT-3: 集中初始登录触发同设备指纹关联封禁
- **根因**：12个店铺在同一设备登录，Canvas/WebGL/屏幕/字体等硬件指纹完全相同
- **修复**：14-21天分散登录，每天1-2店，间隔>6小时

## v8.1 第二轮审查发现的新漏洞

### CRIT-4: SingletonLock致命阻塞
- **根因**：所有Profile共享Edge User Data根目录的SingletonLock文件，无法并发启动
- **攻击演示**：
```python
# 两个shop的context不能同时存活
ctx1, page1 = await manager.open_shop(1)  # Edge锁住User Data根目录
ctx2, page2 = await manager.open_shop(2)  # 💥 崩溃：SingletonLock冲突
```
- **修复（v8.2）**：每个店铺独立User Data目录
```python
EDGE_BASE = r'C:\Users\Administrator\AppData\Roaming\DouDianBrowsers'
def _get_user_data_dir(self, shop_id):
    return os.path.join(EDGE_BASE, f'shop_{shop_id:02d}', 'User Data')
```

### CRIT-5: 设备指纹完全不可变
- **根因**：Canvas/WebGL/音频/屏幕/字体/操作系统等硬件指纹在时间分散后仍然完全相同
- **重要判断**：同一主体合法多店（无货源ERP模式）可接受；抖店后台报备"关联店铺"可降低风险
- **修复**：在抖店后台报备 + 观察Phase 1登录后是否触发风控

### CRIT-6: Profile损坏无恢复路径
- **根因**：storageState只在初始登录时备份一次，14-21天的Cookie续期从未备份
- **攻击场景**：第20天Profile损坏 → 恢复的是第1天的过时Cookie（早已过期）
- **修复（v8.2）**：每次保活成功后立即生成新DPAPI备份+GPG加密scp到Linux

## v8.2 新架构：Profile Native持久化

### 核心转变

```
v8.0（旧）：storageState中介模式
  Edge Profile → 导出state.json → 保活用state.json恢复 → 导出新state.json → 覆盖
  问题：备份覆盖本源，双向不同步，Profile逐渐腐烂

v8.2（新）：Profile Native持久化模式
  Edge Profile = 黄金副本（唯一真相源）
  launchPersistentContext直接操作Profile → 自动保存 → 无需中间文件
  storageState仅作灾难恢复备份（加密存储，不参与日常保活）
```

### 关键实现

```python
EDGE_BASE = r'C:\Users\Administrator\AppData\Roaming\DouDianBrowsers'

def _get_user_data_dir(self, shop_id: int) -> str:
    """每个店铺独立的User Data目录（解决SingletonLock）"""
    return os.path.join(EDGE_BASE, f'shop_{shop_id:02d}', 'User Data')

async def open_shop(self, shop_id, headless=True):
    user_data_dir = self._get_user_data_dir(shop_id)
    os.makedirs(user_data_dir, exist_ok=True)
    
    context = await pw.chromium.launch_persistent_context(
        user_data_dir=user_data_dir,
        channel='msedge',
        headless=headless,
        args=['--disable-blink-features=AutomationControlled'],
        ignore_default_args=['--enable-automation'],
        executable_path=EDGE_EXE,
    )
    
    # 新页面自动注入反检测
    context.on('page', lambda page: asyncio.create_task(self._inject_stealth(page)))
    
    # 设置只读防火墙
    await self._setup_readonly_firewall(context)
    
    return context
```

## v8.2 新发现：browser-use Agent与Playwright Context不兼容

- **根因**：browser-use的`Agent`类期望`Browser`对象，不接受外部`BrowserContext`
- **后果**：Agent启动全新浏览器实例，完全绕过你的Profile和反检测
- **修复**：弃用browser-use Agent，改用Playwright + MiniMax API直接实现

### 替代方案：MiniMax API直接调用

```python
from openai import OpenAI

class ShopBrowsingAgent:
    def __init__(self, api_key: str):
        self.client = OpenAI(
            api_key=api_key,
            base_url='https://api.minimax.chat/v1',
        )
    
    async def run(self, page, task: str, max_steps: int = 10) -> str:
        for step in range(max_steps):
            # 1. 截图
            screenshot = await page.screenshot()
            
            # 2. 提取关键DOM
            dom = await page.evaluate("""() => {
                const elements = document.querySelectorAll('a, button, input, [role="button"]');
                return Array.from(elements).slice(0, 30).map(el => ({
                    tag: el.tagName,
                    text: el.innerText?.substring(0, 50),
                }));
            }""")
            
            # 3. 调用MiniMax
            response = self.client.chat.completions.create(
                model='MiniMax-M2.7-highspeed',
                messages=[{
                    'role': 'user',
                    'content': f"""任务: {task}\n\n只读模式：只能查看和提取信息，不能执行任何修改操作。\n\n当前页面可交互元素:\n{json.dumps(dom, ensure_ascii=False)}\n\n请决定下一步操作（scroll_down/scroll_up/click[N]/wait/done）"""
                }],
                max_tokens=100,
                temperature=0,
            )
            
            decision = response.choices[0].message.content.strip()
            
            # 4. 执行决策（略）
            ...
        
        return 'completed'
```

## v8.2 新实现：Playwright Route只读防火墙

```python
async def setup_readonly_firewall(context):
    """页面级只读防火墙：拦截所有写操作"""
    async def block_mutations(route, request):
        if request.method not in ['GET', 'HEAD', 'OPTIONS']:
            url = request.url
            dangerous = ['/product/add', '/product/update', '/product/delete',
                         '/sku/update', '/order/cancel', '/order/refund']
            if any(p in url for p in dangerous):
                await route.abort()  # 阻止危险写操作
                return
        await route.continue_()
    
    await context.route('https://*.jinritemai.com/**', block_mutations)
```

## 关键教训

1. **架构转变引入新漏洞**：从storageState切换到Profile Native看似解决了CRIT-1，但暴露了全新的CRIT-4（SingletonLock）。每次架构重构都要重新全面审查。

2. **"已修复"可能是假象**：v8.1声称"分散登录消除了CRIT-3"，但时间分散不解决设备指纹相同问题——CRIT-3仍然存在。

3. **实现细节决定成败**：v8.1的核心架构正确，但用共享User Data目录导致SingletonLock崩溃。正确实现需要12个独立目录。

4. **验证先行**：win32crypt在3号节点可用
   ```bash
   ssh 192.168.0.107 "python -c \"import win32crypt; print('OK')\""
   ```

5. **两轮审查揭示不同维度**：
   - 第一轮（v8.0）：架构层漏洞（storageState循环、集中保活、集中登录）
   - 第二轮（v8.1）：实现层漏洞（SingletonLock、Profile损坏恢复）
   - 复杂方案通常需要2轮以上才能全面暴露问题

## 目录结构（v8.2）

```
C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\
├── shop_01\
│   └── User Data\          (独立Edge Profile)
├── shop_02\
│   └── User Data\
├── ...
├── shop_12\
│   └── User Data\
└── backups\               (加密storageState备份)
    ├── shop_01\
    │   ├── state.enc.1   (最新)
    │   ├── state.enc.2   (历史1)
    │   └── state.enc.3   (历史2)
    └── shop_02\
```
