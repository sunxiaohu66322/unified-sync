# STT服务 (Speech-to-Text) 项目笔记

## 基本信息
- **服务地址**: http://127.0.0.1:9977/
- **位置**: 3号Win `F:\stt-20250805\`，Linux备份 `/mnt/hdd/projects/stt/`
- **技术栈**: Flask后端(start.py) + layui前端 + Whisper模型
- **启动**: `pythonw`后台运行，端口9977，必须cd到根目录
- **systemd**: 无（Windows服务，用pythonw后台）

## 2026-05-09 功能改进方案（DeepSeek对弈中）

### 三个需求
1. **上传文件持久化**：页面刷新后已上传文件信息不丢失，可管理（删除/清空/刷新）
2. **文件选择过滤**：自动过滤非音视频文件，不报错，静默忽略
3. **去重提示**：已扫描文件提示"已处理"，不阻止但提醒

### 方案演进
- **v1方案**: uploaded用wav_name作key → DeepSeek发现3🔴+2🟠+3🟡漏洞
- **v2方案**: 独立uploaded_files.json + 后端类型校验 + threading.Lock → DeepSeek又发现3🔴+2🟠+2🟡
- **v2关键新问题**:
  1. /process强依赖uploaded_files.json破坏现有功能（应改软依赖）
  2. 双锁设计可能死锁（锁顺序未统一）
  3. /uploaded/clear_all无访问控制
- **v3方案**: 待生成（需修复v2漏洞后继续对弈）

### 鲁班介入时机
- 方案设计阶段（当前）：不走鲁班，纯文档
- 代码实现阶段：**必须走鲁班**，改start.py和前端HTML/JS

### 历史踩坑（来自MEMORY）
- PowerShell写set.ini坏编码→用Python
- set.ini不要[DEFAULT]
- NSSM不兼容PyInstaller→用pythonw
- 改前端前必须备份
- choose追加模式不清空pending_files
- 简化版UI=固定中文/medium/srt/自动导出

## 关键文件
- `start.py` — Flask主服务，所有API端点
- `templates/index.html` — 前端页面（layui）
- `tasks_history.json` — 任务历史持久化
- `set.ini` — 配置文件
