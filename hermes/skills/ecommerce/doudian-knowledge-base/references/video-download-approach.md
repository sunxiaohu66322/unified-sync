# 抖店学习中心视频下载方案

## 背景

抖店学习中心1749篇文章中，232篇含270个视频。视频ID已通过API扫描获取，存储在 `/mnt/hdd/knowledge/videos/video_manifest.json`。

## video_id格式

| 前缀 | 数量 | 示例 |
|------|------|------|
| v021 | 125 | v02197g10001... |
| v031 | 66 | v03197g10001... |
| v0d1 | 65 | v0d197g10001... |
| 短数字(5-6位) | 7 | 87898, 101044 |
| 32位hex | 7 | 04ed2829..., f579ebc4... |

## 已验证失败的方案

### 1. bdvod.ecombd.com 直链（超时）
```
https://bdvod.ecombd.com/{video_id}/mp4/h264/1080p/{video_id}.mp4
https://bdvod.ecombd.com/{video_id}/mp4/h264/720p/{video_id}.mp4
https://bdvod.ecombd.com/{video_id}/mp4/h264/480p/{video_id}.mp4
```
全部 HTTPSConnectionPool Read timed out。即使加 Referer/User-Agent 头也超时。

### 2. 字节CDN域名（超时）
```
https://sf3-hsc-cdn-tos.pstatp.com/{video_id}/mp4/h264/1080p/{video_id}.mp4
```
同样超时。

### 3. douyinvod.com（403）
```
https://v26-web.douyinvod.com/{video_id}/mp4/h264/1080p/{video_id}.mp4
```
返回403 Forbidden，需要鉴权。

### 4. 抖店学习中心API（404）
```
https://school.jinritemai.com/api/article/detail?id={article_id}
https://school.jinritemai.com/api/video/play?vid={video_id}
```
均返回404，这些API端点不存在。

## 推荐方案：Playwright拦截

### 步骤
1. 用Playwright打开含视频的文章页面（需登录cookies）
2. 监听网络请求，捕获 `.mp4` 请求的完整URL
3. 提取带鉴权参数的播放URL
4. 用该URL批量下载视频

### 伪代码
```python
from playwright.sync_api import sync_playwright

video_urls = {}

def handle_request(request):
    if '.mp4' in request.url and 'video' in request.url.lower():
        video_urls[article_id] = request.url

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context()
    # 加载cookies
    context.add_cookies(cookies)
    page = context.new_page()
    page.on('request', handle_request)
    
    for article_id in articles_with_videos:
        page.goto(f'https://school.jinritemai.com/doudian/article/{article_id}')
        page.wait_for_timeout(3000)  # 等待视频加载
    
    browser.close()
```

### 注意事项
- 需要有效的登录cookies
- 视频可能是懒加载，需要滚动到视频区域或点击播放
- CDN URL可能有时效性，获取后需尽快下载
- 短数字ID和hex ID的视频可能来自不同CDN，需要分别处理

## 下载后处理

1. 视频保存到 `/mnt/hdd/knowledge/videos/{article_id}_{video_name}.mp4`
2. 用Whisper转写为文字
3. 转写文本入库ChromaDB（doudian_v3集合，source=video）
