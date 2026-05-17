# jianchang512/stt 项目参考

## 项目概述

GitHub: https://github.com/jianchang512/stt
本地视频/音频转字幕工具，基于 faster-whisper + Flask WebUI。
支持批量处理、OpenAI 兼容 API（`/v1/audio/transcriptions`）。

## 架构特点

```
ROOT_DIR = os.getcwd()   # 关键：所有路径相对于工作目录！
├── templates/           # Flask 模板（必须有 index.html）
├── static/              # 静态资源
│   ├── layui/           # UI框架
│   └── tmp/             # 上传文件 + 生成的wav/srt
├── models/              # faster-whisper 模型目录
├── set.ini              # 配置文件
├── stslib/              # 本地模块（cfg.py, tool.py）
├── start.py             # 主程序
└── tasks_history.json   # 任务持久化（自添加）
```

**陷阱：ROOT_DIR = os.getcwd()**
- 必须从项目根目录启动 `python start.py`
- 否则 templates/static 路径全部失效
- templates/index.html 不存在 → 刷新页面空白（Flask 渲染失败）

## 关键内存状态（进程内）

```python
# cfg.py 中的模块级变量
TASK_QUEUE = []           # 等待处理的任务队列
progressbar = {}          # {key: 0.0~1.0} 实时进度
progressresult = {}       # {key: "文字结果" | "error:..."} 完成结果
MODEL_DICT = {}           # 已加载的模型缓存
```

**问题：刷新页面丢失所有状态**
- 内存 dict 不持久化
- 前端不知道之前有哪些 key 在处理
- 解决：自实现 `tasks_history.json` 持久化

## 任务持久化方案（已实现）

### DB 格式
```json
[
  {
    "key": "文件名模型语言格式",
    "wav_name": "xxx.wav",
    "model": "base",
    "language": "zh",
    "data_type": "srt",
    "save_dir": "",
    "status": "pending|processing|done|error|queued",
    "progress": 0.0,
    "result": "文字内容或null",
    "created_at": "2026-05-08 06:00:00",
    "finished_at": "2026-05-08 06:05:00"
  }
]
```

### 新增 API
| 端点 | 方法 | 说明 |
|------|------|------|
| `/tasks` | GET | 获取所有任务（合并DB+内存实时状态） |
| `/tasks/delete` | POST | 批量删除（body: `{"keys": [...]}`）|
| `/tasks/clear_all` | POST | 清空所有任务 |

### 启动恢复逻辑
```python
# 启动时扫描 tasks_history.json
# pending/processing 状态且文件仍存在 → 重新入队
# 文件已丢失 → 标记 error
```

## 快速诊断

```bash
# 查端口
ss -tlnp | grep 9977

# 查进程
ps aux | grep start.py | grep -v grep

# 查日志
tail -f /path/to/sts.log

# 查任务DB
cat /path/to/tasks_history.json | python3 -m json.tool
```

## 部署位置

- **3号 Windows** (`192.168.0.107`)：C:\Users\Administrator\
  - `start.py` → 主程序
  - `templates/index.html` → 页面模板
  - `static/layui/` → UI静态文件
  - Python: `C:\Python311\python.exe`
  - GPU: RTX 2060 (6GB), CUDA 12.6

## 前端改进要点

1. **页面加载时调用 `/tasks`** → 自动恢复历史任务列表
2. **有 processing 任务时** → 每3秒轮询刷新
3. **每条任务带 checkbox** → 支持批量删除
4. **弹窗查看结果** → 支持复制

## 改进后的 start.py 关键代码片段

```python
# 任务持久化读写（线程安全 + 文件锁）
TASKS_DB = os.path.join(ROOT_DIR, 'tasks_history.json')

def _read_tasks():
    if not os.path.exists(TASKS_DB): return []
    with open(TASKS_DB, 'r', encoding='utf-8') as f:
        fcntl.flock(f, fcntl.LOCK_SH)
        try: return json.load(f)
        finally: fcntl.flock(f, fcntl.LOCK_UN)

def _write_tasks(tasks):
    with open(TASKS_DB, 'w', encoding='utf-8') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try: json.dump(tasks, f, ensure_ascii=False, indent=2)
        finally: fcntl.flock(f, fcntl.LOCK_UN)
```

## 常见问题

| 症状 | 原因 | 解决 |
|------|------|------|
| 刷新页面空白 | templates/index.html 缺失 | 补回模板文件 |
| 刷新后任务全消失 | 内存状态未持久化 | 实现 tasks_history.json |
| GPU 占用0% | devtype=cpu | set.ini 改为 devtype=cuda |
| 上传失败 | ffmpeg 不在 PATH | 确认 ffmpeg 安装 |
| 端口连不上 | 服务未启动 | `python start.py` 重新启动 |
