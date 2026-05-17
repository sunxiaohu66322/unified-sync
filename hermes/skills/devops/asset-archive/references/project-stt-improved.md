# jianchang/stt 改进版 — 项目存档

## 基本信息

- **资产ID**: A0312（待资产管理器确认）
- **源项目**: https://github.com/jianchang512/stt
- **用途**: 视频/音频转文字字幕（faster-whisper + Flask）
- **部署位置**: 3号 Windows (`192.168.0.107`) C:\Users\Administrator\
- **GPU**: RTX 2060 6GB, CUDA 12.6
- **Python**: C:\Python311\python.exe

## 改进内容

### 问题1：刷新页面空白
**原因**: `templates/index.html` 文件不存在，Flask render_template 失败
**解决**: 从 GitHub 原始模板恢复

### 问题2：刷新页面任务全消失
**原因**: `progressbar`/`progressresult` 是进程内内存 dict，刷新页面后前端不知道 key 状态
**解决**: 实现 `tasks_history.json` 持久化 + 新增管理 API

### 新增 API
- `GET /tasks` — 获取所有任务（含实时进度）
- `POST /tasks/delete` — 批量删除
- `POST /tasks/clear_all` — 清空全部

### 新增前端功能
- 页面加载时自动恢复历史任务列表
- 正在处理时每3秒自动刷新
- 每条任务左侧 checkbox
- 全选 / 删除选中 / 清空全部 按钮
- 弹窗查看完整识别结果

## 文件清单

| 文件 | 位置 | 说明 |
|------|------|------|
| start.py | C:\Users\Administrator\ | 改进版主程序 |
| templates/index.html | C:\Users\Administrator\templates\ | 改进版前端 |
| static/layui/ | C:\Users\Administrator\static\layui\ | UI框架（需从GitHub拉取）|
| tasks_history.json | C:\Users\Administrator\ | 任务持久化（运行后生成）|

## 部署步骤

1. 上传 `start.py` 到 `C:\Users\Administrator\`
2. 上传 `templates/index.html` 到 `C:\Users\Administrator\templates\`
3. 确保 `static/layui/` 存在（含 `layui.js` + `css/layui.css`）
4. 从项目根目录启动：`python start.py`
5. 访问 `http://127.0.0.1:9977/`

## 关键代码片段

### 任务持久化（start.py）
```python
TASKS_DB = os.path.join(ROOT_DIR, 'tasks_history.json')

def _read_tasks():
    if not os.path.exists(TASKS_DB): return []
    with open(TASKS_DB, 'r') as f:
        fcntl.flock(f, fcntl.LOCK_SH)
        return json.load(f)

def _write_tasks(tasks):
    with open(TASKS_DB, 'w') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        json.dump(tasks, f, ensure_ascii=False, indent=2)
```

### 启动时恢复队列
```python
tasks = _read_tasks()
for t in tasks:
    if t.get('status') in ('pending', 'processing'):
        wav_file = os.path.join(cfg.TMP_DIR, t['wav_name'])
        if os.path.exists(wav_file):
            cfg.TASK_QUEUE.append({...})
```

## 已知未完成

- MD 文件下载问题（用户提到抖音下载器会产生空 1KB MD 文件，非本项目问题）
