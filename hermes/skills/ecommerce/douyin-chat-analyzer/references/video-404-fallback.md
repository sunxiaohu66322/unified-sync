# 视频404降级方案 (2026-05-13)

## 场景
抖音短链接重定向后返回404（视频已删除/私密），豆包和下载器都无法获取内容。

## 降级链路
```
视频链接404 → 提取分享文案标题 → web搜索 → CSDN/博客园文字稿 → 整理输出
```

## 步骤

### 1. 确认视频不可用
```bash
curl -sI -L "https://v.douyin.com/XXXX/" | grep "HTTP/"
# 最终重定向到 douyin.com/video/XXX 返回404 → 视频不可用
```

### 2. 提取搜索关键词
从分享文案中提取标题，去掉标签(#xxx)和链接：
- 原文：`顶级Multi Agent Harness 工程实践 AI工程师大会干货!顶级Multi Agent Harness 工程实践... # 与ai同行 # 科技下一站 # openclaw # harness # ai工具  https://v.douyin.com/xxx/`
- 搜索词：`"顶级Multi Agent Harness" 工程实践 Claude Code Codex MCP`

### 3. Web搜索
用minimax_web_search搜索，优先找CSDN/博客园的完整文字稿（技术类视频经常有人搬运到博客）。

### 4. 提取CSDN文章内容
```bash
curl -s "https://blog.csdn.net/xxx/article/details/154201999" | python3 -c "
import sys, re, html
content = sys.stdin.read()
match = re.search(r'article_content.*?>(.*?)</div', content, re.DOTALL)
if match:
    text = re.sub(r'<[^>]+>', '\n', match.group(1))
    text = html.unescape(text)
    text = re.sub(r'\n{3,}', '\n\n', text).strip()
    print(text)
"
```

### 5. 整理输出
按视频分析标准格式整理：标题/摘要/核心内容/亮点

## 注意事项
- CSDN文章可能有HTML实体编码（&#xff0c;等），需要html.unescape()
- 文章可能很长，分两次提取（前半+后半）
- 不是所有视频都有博客文字稿，搜索无结果时告知用户
