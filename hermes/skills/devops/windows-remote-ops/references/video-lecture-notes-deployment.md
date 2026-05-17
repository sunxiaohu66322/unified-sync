# Video Lecture Note Taker — 部署记录

## 项目位置
- **Windows**: `D:\SimonApp\video-lecture-notes\`
- **本地源码**: `/tmp/video_lecture_notes/`

## 架构
```
输入视频 → ffmpeg音频提取 → Silero VAD分段 → Whisper转写
                    ↓                              ↓
              视频截帧 → PaddleOCR识别课件 → 多模态去重
                                                      ↓
                                              阿里云百炼qwenvl-plus API
                                                      ↓
                                               最终Markdown笔记
```

## 依赖及安装状态（Windows 3号节点）

| 包 | 状态 | 安装命令 |
|---|---|---|
| gradio | ✅ 已装 | `pip install gradio` |
| pyyaml | ✅ 已装 | (预装) |
| python-dotenv | ✅ 已装 | (预装) |
| tqdm, pillow | ✅ 已装 | (预装) |
| numpy | ✅ 已装 | (预装) |
| ffmpeg-python | ✅ 已装 | `pip install ffmpeg-python` |
| pydub | ✅ 已装 | (预装) |
| opencv-python | ✅ 已装 | (预装) |
| torch | ✅ 已装 | (预装 via openai-whisper) |
| torchaudio | ✅ 已装 | `pip install torchaudio` |
| whisper | ✅ 已装 | (预装 via openai-whisper) |
| faster-whisper | ✅ 已装 | `pip install faster-whisper` |
| silero-vad | ✅ 已装 | `pip install silero-vad`（PyPI，非GitHub） |
| paddlepaddle | ✅ 已装 | `pip install paddlepaddle` |
| paddleocr | ✅ 已装 | `pip install paddleocr` |
| imagehash | ✅ 已装 | `pip install imagehash` |
| dashscope | ✅ 已装 | `pip install dashscope` |
| openai | ✅ 已装 | (预装) |
| aiofiles, python-multipart | ✅ 已装 | `pip install aiofiles python-multipart` |

## requirements.txt 修复

原文件用了 GitHub URL (`silero-vad @ https://github.com/snakers4/silero-vad/archive/refs/heads/master.zip`)，这会403。已修正为 `silero-vad`（PyPI）。

## 使用前必做

1. 配置 `.env`（复制 `.env.example`）:
   ```
   DASHSCOPE_API_KEY=sk-xxxxx   # 阿里云百炼API密钥
   ```
2. 确保 ffmpeg 在 PATH 中

## 启动

```powershell
cd D:\SimonApp\video-lecture-notes
python app.py
```

## 踩坑记录

- **silero-vad**: GitHub URL 403，用PyPI包名即可
- **paddleocr**: 安装慢(~5分钟)，超时不要反复重试，确认 `pip show paddleocr` 有输出即可
- **MCP timeout**: pip大包安装走SSH直接执行，不要走MCP工具
