# 抖店下载器增强方案

**状态**：阶段1.3完成，阶段1.4待实施
**日期**：2026-05-12
**更新**：2026-05-13

## 背景

用户期望的端到端流程：
```
用户发链接 → Hermes识别 → 转发给豆包 → 获取答案 → 回传给用户
```

当前痛点：
1. 抖店RPA处理任务时，豆包系统需要等待（任务轮排）
2. 下载器的文件处理部分（RPA没有覆盖）需要Hermes接手

## 系统现状（2026-05-13验证）

### 项目结构
```
D:\SimonApp\douyin-downloader\
├── douyin_downloader_main.py   # 主程序，3738行PyQt5
├── doubao_ssh_client.py        # Windows端SSH封装类（3869字节）
├── doubao_lite_v3.py          # 豆包Playwright客户端（Windows）
└── doubao_cookies.json        # 豆包Cookie

~/doubao/ (Linux端)
├── doubao_client.py            # 豆包Playwright客户端（446行）
└── doubao_cookies.json        # 豆包Cookie
```

### 豆包调用架构（已验证通）
```
Windows → SSH(simon@192.168.0.194) → Linux ~/doubao/doubao_client.py --input-json --output-json
```

**验证结果**：
- SSH连接：✅ `paramiko SSH OK`
- 豆包JSON模式：✅ `status=success, len=1154, time=23s`
- 端到端测试（抖音家具店铺）：✅ 2204字回复
- 端到端测试（Claude视频分析）：✅ 1154字符回复

### doubao_ssh_client.py 接口
```python
from doubao_ssh_client import DoubaoSSHClient

client = DoubaoSSHClient()
result = client.call_doubao(url, prompt, timeout=180)
# result = {"status": "success", "len": N, "reply": "...", "title": "..."}
```

## 待实施工作

### 阶段1.4：集成到下载器
- [ ] 确认下载器主程序路径
- [ ] 阅读 `fetch_and_download_single` 函数
- [ ] 引入 `doubao_ssh_client.py`
- [ ] 并行调用豆包（threading.Thread）
- [ ] 数据通过共享变量传递

### 阶段2：MiniMax合并+GUI
- [ ] MiniMax API集成
- [ ] GUI右侧输出面板
- [ ] .txt文件保存逻辑
- [ ] 端到端测试

## 任务轮排规则

**用户明确要求**：如果RPA正在用豆包，等它做完再执行。任务可以排队轮排，不需要抢占。

**当前设计**：
- 豆包跑在1号Linux，不与RPA冲突
- 豆包任务队列：先到先服务，不需要抢占机制
