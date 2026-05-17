# STT视频转文字服务部署参考（Windows 3号机）

## 服务信息
- **端口**: 9977
- **项目目录**: `F:\stt-20250805\`（不是 `C:\Users\Administrator\`！）
- **Python**: `C:\Python311\python.exe`
- **GPU**: RTX 4070 SUPER, CUDA 12.1
- **模型路径**: `E:\BaiduSyncdisk\models\faster-whisper`
- **开源项目**: jianchang512/stt (GitHub)

## 关键踩坑

### 1. fcntl在Windows不存在
`fcntl` 是Linux独有的文件锁模块，Windows上 `import fcntl` 直接报 `ModuleNotFoundError`。

**跨平台文件锁方案**：
```python
if sys.platform == 'win32':
    import msvcrt
    def _lock_file(f):
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
    def _unlock_file(f):
        try:
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        except:
            pass
else:
    import fcntl
    def _lock_file(f):
        fcntl.flock(f, fcntl.LOCK_EX)
    def _unlock_file(f):
        fcntl.flock(f, fcntl.LOCK_UN)
```

### 2. ROOT_DIR = os.getcwd() 陷阱
`stslib/cfg.py` 中 `ROOT_DIR = os.getcwd()`，服务必须从项目目录启动，否则找不到 `set.ini`、`templates/`、`static/` 等。

**正确启动方式**：
```powershell
# 必须设置WorkingDirectory！
Start-Process -FilePath "C:\Python311\pythonw.exe" `
  -ArgumentList "-X utf8 F:\stt-20250805\start.py" `
  -WorkingDirectory "F:\stt-20250805" `
  -WindowStyle Hidden
```

### 3. BrowserClaw navigate() SSRF阻止内网IP
`bc.navigate('http://192.168.0.107:9977/')` 会被SSRF策略阻止。用CDP直连或SSH+curl替代。

### 4. layui静态文件
原项目 `static/layui/` 包含CSS/JS/字体，必须完整复制。缺少会导致页面样式和功能异常。

## 改进版功能（2026-05-08部署）

### 任务持久化
- 任务历史写入 `tasks_history.json`（项目根目录）
- 页面刷新后自动恢复历史任务
- 启动时恢复pending任务到队列

### 任务管理API
- `GET /tasks` — 获取所有任务历史
- `POST /tasks/delete` — 批量删除（body: `{"keys": [...]}`）
- `POST /tasks/clear_all` — 清空所有任务

### 前端功能
- 页面加载自动调用 `/tasks` 恢复历史
- 勾选框 + 全选 + 批量删除

## 文件清单
- `F:\stt-20250805\start.py` — 改进版后端（跨平台文件锁+任务持久化+3个新API）
- `F:\stt-20250805\templates\index.html` — 改进版前端（历史恢复+勾选管理）
- `F:\stt-20250805\static\layui\` — layui静态文件
- `F:\stt-20250805\tasks_history.json` — 任务持久化数据

## Linux备份
- `/mnt/hdd/projects/stt/start.py`
- `/mnt/hdd/projects/stt/templates/index.html`
