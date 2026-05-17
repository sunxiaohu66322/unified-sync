# Playwright + markitdown SPA爬取模式

## 核心问题
SPA页面（如抖店学习中心）内容由JS动态渲染，纯HTTP请求拿不到内容。

## 解决方案：Playwright渲染 + markitdown转MD

```python
from playwright.sync_api import sync_playwright
from markitdown import MarkItDown
import io

md = MarkItDown()

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, channel='chrome',
        args=['--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage', '--no-proxy-server'],
        proxy={'server': 'direct://'})
    ctx = browser.new_context(viewport={'width': 1920, 'height': 1080},
        user_agent='Mozilla/5.0 ...')
    page = ctx.new_page()
    
    page.goto(url, wait_until='domcontentloaded', timeout=20000)
    page.wait_for_timeout(2000)
    
    # 关键：先提取正文区域HTML，避免导航栏等噪音
    article_html = page.evaluate('''() => {
        const selectors = [
            '[class*="article-content"]',
            '[class*="content-detail"]',
            '[class*="rich-text"]',
            '[class*="markdown-body"]',
            'article', 'main'
        ];
        for (const sel of selectors) {
            const el = document.querySelector(sel);
            if (el && el.innerHTML.trim().length > 200) {
                return el.outerHTML;
            }
        }
        const body = document.querySelector('#root');
        return body ? body.outerHTML : document.body.outerHTML;
    }''')
    
    # 用markitdown转MD（必须用convert_stream，不能用convert）
    stream = io.BytesIO(article_html.encode('utf-8'))
    result = md.convert_stream(stream, extension='.html')
    content = result.text_content.strip()
    
    # 回退：如果markitdown提取太少，用innerText
    if len(content) < 100:
        content = page.evaluate('() => document.querySelector("main")?.innerText || ""')
    
    browser.close()
```

## 陷阱

1. **`md.convert(html_string)` 会把字符串当文件路径** — 必须用 `md.convert_stream(io.BytesIO(html.encode()), extension='.html')`
2. **`md.convert_url()` 对SPA无效** — 返回空内容，因为SPA需要JS渲染
3. **全页HTML带噪音** — `page.content()` 包含导航栏、侧边栏等，必须先提取正文区域
4. **输出缓冲** — 后台运行用 `-u` 标志：`python -u script.py`
5. **venv环境** — markitdown装在venv里，必须用venv的python

## 依赖安装

```bash
python3 -m venv /path/to/venv
/path/to/venv/bin/pip install markitdown playwright
```
