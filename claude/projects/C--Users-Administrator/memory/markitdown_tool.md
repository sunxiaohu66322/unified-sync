---
name: MarkItDown Tool
description: Microsoft markitdown v0.1.5 已安装，用于将各种文档格式转为 Markdown，支持知识库爬取场景
type: reference
originSessionId: 77858dee-534a-4903-b4ef-e5e92f89b79c
---
## MarkItDown - 文档转 Markdown 工具

**版本**: 0.1.5（最新）
**安装方式**: `pip install "markitdown[all]"`（已安装所有可选依赖）
**Python**: 3.11.9

### 支持的格式
- PDF、Word(.docx)、Excel(.xlsx/.xls)、PowerPoint(.pptx)
- HTML、JSON、CSV、XML
- 图片（EXIF + OCR）、音频（转录）、YouTube URL
- ZIP（遍历内容）、EPub
- Azure Document Intelligence

### 常用命令
```bash
# 命令行
markitdown document.pdf -o output.md
markitdown spreadsheet.xlsx > output.md
cat file.html | markitdown

# Python API
from markitdown import MarkItDown
md = MarkItDown()
result = md.convert("file.pdf")        # 本地文件
result = md.convert_url("https://...")  # URL
print(result.text_content)
```

### 知识库场景
爬取网页/文档后，用 markitdown 统一转为 Markdown，再配合 Ollama nomic-embed-text 生成向量嵌入，导入知识库。

### OCR/图片描述
需配合 LLM client：
```python
from openai import OpenAI
md = MarkItDown(llm_client=OpenAI(), llm_model="gpt-4o")
result = md.convert("image.jpg")
```