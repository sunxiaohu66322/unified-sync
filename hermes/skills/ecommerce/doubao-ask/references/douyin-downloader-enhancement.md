# 抖in下载器增强方案

**状态**：已论证，方案确定，待分阶段实施
**日期**：2026-05-12

## 背景

用户有一个Windows端抖音下载器（douyin_downloader_main.py，3738行PyQt5），需要增强：
1. 单链接下载时同时调用豆包提取内容
2. 合并Whisper字幕 + 豆包内容 → MiniMax纠错合并
3. GUI右侧显示输出
4. 生成`.srt` + `.txt`两个文件

## 现有系统

### 项目结构（Windows端）
```
D:\SimonApp\douyin-downloader\
├── douyin_downloader_main.py  # 主程序，3738行PyQt5
├── doubao_lite.py             # Windows端豆包客户端（452行Playwright）
├── ask_doubao_v3.py          # 豆包提取脚本
├── doubao_cookies.json        # 豆包Cookie
└── chrome-profile/            # 浏览器Profile
```

### 现有单链接下载流程
1. `fetch_and_download_single()` 解析URL → 获取aweme_id
2. `fetch_single_aweme()` 获取视频详情
3. 下载视频到 `J:\抖音视频\{作者昵称}\`
4. STT语音识别（`http://127.0.0.1:9977/api`，Whisper本地）
5. 保存`.srt`字幕文件

### 豆包（Linux端）
- 位置：1号Linux，~/doubao/doubao_client.py
- 通过SSH调用，Windows→Linux

## 方案架构

```
用户粘贴链接 → 点击单链接下载
                        │
            ┌───────────┴───────────┐
            ▼                       ▼
      [路A: 原有流程]        [路B: 新增豆包]
      下载视频               SSH→Linux→豆包
      ↓                      ↓
      Whisper STT            提取内容
      (本地字幕.srt)          (标题/逐字稿/观点)
            │                       │
            └───────────┬───────────┘
                        ▼
                 [路C: MiniMax合并]
                 纠错+合并两个信息源
                        │
            ┌───────────┴───────────┐
            ▼                       ▼
      [GUI右侧输出]           [.txt文件保存]
      实时显示进度             详尽内容文档
```

## 关键技术决策

| 问题 | 决策 | 理由 |
|------|------|------|
| 豆包运行位置 | Linux端（SSH调用） | 已有的稳定环境，不引入Windows依赖 |
| MiniMax接入 | 直接API调用 | 任务单一明确，无需Agent复杂封装 |
| 并行方式 | Python threading + QThread | 数据共享简单，GUI不阻塞 |
| SSH连接 | paramiko | 比subprocess稳定，有连接池+重试 |

## MiniMax Prompt模板

```python
def build_minimax_merge_prompt(whisper_subtitle: str, doubao_content: str) -> str:
    return f"""你是一个专业的视频内容编辑助手。将两个来源的信息合并成准确完整的视频内容描述。

**输入：**
1. 语音识别字幕(Whisper，可能有识别错误): {whisper_subtitle}
2. AI内容提取(豆包，通常更准确): {doubao_content}

**规则：**
1. 以豆包内容为主参考
2. Whisper与豆包矛盾处以豆包为准
3. Whisper的细节(如数字/人名)可补充进豆包
4. 输出JSON格式: {{"merged_text": "...", "source": "minimax_merge"}}

请处理："""
```

## 失败模式处理

| 失败模式 | 处理 |
|----------|------|
| 豆包返回空 | 以Whisper字幕为准 |
| 非公开视频(5-6%) | 不重试，告知用户 |
| SSH连接失败 | paramiko重试3次 |
| MiniMax超时 | 降级为Whisper字幕 |

## 分阶段实施

### 阶段1（明天）：豆包集成
- [ ] SSH paramiko封装
- [ ] 豆包调用脚本（Linux）
- [ ] Windows端调用+结果回传

### 阶段2（后天）：MiniMax合并+GUI
- [ ] MiniMax API集成
- [ ] GUI右侧输出面板
- [ ] .txt文件保存逻辑

### 阶段3（未来）：视频图片识别
- 预留接口

## 已知约束

- Windows端Python 3.11，PyQt5
- STT服务在本地Whisper
- 豆包Cookie在Linux，不与Windows共享
- 单次任务可能超过5分钟，需要超时处理
