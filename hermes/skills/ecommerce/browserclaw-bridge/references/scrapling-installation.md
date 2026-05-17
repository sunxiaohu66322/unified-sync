# Scrapling v0.4.7 安装与API参考

## 安装步骤（1号Linux — 主系统）

```bash
# 1. 克隆到机械硬盘
cd /mnt/hdd/projects
git clone https://github.com/D4Vinci/Scrapling.git

# 2. 创建venv并安装（PEP 668规避）
python3 -m venv /mnt/hdd/projects/scrapling-venv
source /mnt/hdd/projects/scrapling-venv/bin/activate
pip install scrapling[all]

# 3. 安装浏览器依赖（Playwright）
scrapling install

# 4. 验证
python3 -c "from scrapling import Selector, Fetcher, StealthyFetcher, DynamicFetcher; print('OK')"
```

**路径**：源码 `/mnt/hdd/projects/Scrapling`，venv `/mnt/hdd/projects/scrapling-venv`

### 3号Windows（已废弃）
原安装于 `D:\SimonApp\Scrapling`，已删除并卸载。所有Scrapling操作迁移到1号Linux。

## 核心模块

### Selector — 自适应解析器
```python
from scrapling import Selector

page = Selector(html_string)

# CSS选择器
items = page.css('div.item')     # → Selectors (列表)
item = items[0]                   # → Selector (单个)

# XPath
items = page.xpath('//div[@class="item"]')

# 按标签查找
items = page.find('p')           # → Selectors
items = page.find_all('p')

# 按文本查找
items = page.find_by_text('价格')

# 自适应：查找相似元素（页面改版后重新定位）
similar = page.find_similar(original_element)

# 生成选择器（用于记录定位策略）
css = element.generate_css_selector()
xpath = element.generate_xpath_selector()

# 属性访问
text = element.text
href = element.attrib['href']
tag = element.tag
```

### Fetcher — HTTP请求
```python
from scrapling import Fetcher

f = Fetcher()
page = f.get('https://example.com')
# page 是 Selector 子类，可直接用css/xpath/find等方法
print(page.status)    # HTTP状态码
print(page.url)       # 最终URL（跟随重定向）
print(page.body)      # 原始响应体

# POST请求
page = f.post('https://api.example.com', data={'key': 'value'})
```

### StealthyFetcher — 反反爬HTTP
```python
from scrapling import StealthyFetcher

sf = StealthyFetcher()
page = sf.fetch('https://protected-site.com')
# TLS指纹伪装 + 浏览器指纹
```

### DynamicFetcher — 真实浏览器渲染
```python
from scrapling import DynamicFetcher

df = DynamicFetcher()
page = df.fetch('https://cloudflare-protected.com')
# Playwright浏览器渲染，可绕过Cloudflare Turnstile等
# 支持headless/headful
```

### Session支持
```python
from scrapling.fetchers import FetcherSession, StealthySession, DynamicSession

# 会话保持Cookie
async with FetcherSession() as session:
    page1 = await session.get('https://example.com/login')
    page2 = await session.get('https://example.com/dashboard')
```

### Spider — 爬虫框架
```python
from scrapling import Spider

class MySpider(Spider):
    start_urls = ['https://example.com']

    def parse(self, response):
        for item in response.css('div.item'):
            yield {
                'title': item.css_first('h2').text,
                'price': item.css_first('.price').text,
            }

# 运行
async for item in MySpider.stream():
    print(item)
```

### CLI
```bash
# 交互式爬虫Shell
scrapling shell

# 提取页面到文件
scrapling extract https://example.com -o output.md    # .md/.txt/.html

# 运行爬虫
scrapling run spider.py --crawldir ./crawl_data

# 暂停/恢复：Ctrl+C暂停，同crawldir重启即恢复
```

## API陷阱（v0.4.7实测）

| 陷阱 | 现象 | 解决 |
|------|------|------|
| `scrapling.parse()` 不存在 | AttributeError: no attribute 'parse' | 用 `Selector(html)` |
| `python -m scrapling install` 失败 | "scrapling is a package and cannot be directly executed" | 用 `scrapling install`（Linux CLI） |
| `css()`返回Selectors不是Selector | `items[0]`正常，但`items.text`报错 | `items[0].text` |
| pip依赖冲突 | browser-use等包版本不兼容 | 不影响scrapling功能，忽略 |

## 依赖冲突详情

scrapling[all]安装后，以下包版本与browser-use冲突（不影响scrapling）：
- aiohttp: 3.13.4 (browser-use要3.13.3)
- anthropic: 0.46.0 (browser-use要0.76.0)
- mcp: 1.27.0 (browser-use要1.26.0)
- openai: 1.109.1 (browser-use要2.16.0)
- pillow: 10.4.0 (browser-use要12.1.1)

## 资产信息
- 资产ID: A0311
- 详情文件: /home/simon/asset-manager/资产管理/详情/A0311.md
- 源码示例: /home/simon/asset-manager/资产管理/详情/A0311_src/
