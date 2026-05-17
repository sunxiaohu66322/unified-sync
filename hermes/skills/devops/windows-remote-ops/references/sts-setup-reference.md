# STS (jianchang512/sts) 语音识别部署参考

## 硬件适配

| 模型 | 参数量 | 显存占用(CUDA,int8) | RTX 2060 6GB可用? |
|------|--------|---------------------|------------------|
| tiny | 39M | ~1GB | ✅ 能跑但效果差 |
| small | 244M | ~2GB | ✅ 可用 |
| medium | 769M | ~5GB | ✅ 推荐，cuda+int8刚好 |
| large-v3 | 1.5B | ~10GB | ❌ 超显存 |
| large-v3-turbo | 809M | ~6GB | ⚠️ 边界，可能OOM |

**推荐**: medium + cuda + int8，平衡精度和显存安全。

## 快速部署 checklist

```bash
# 1. SSH连接
ssh Administrator@192.168.0.107

# 2. 下载模型（通过Python faster-whisper自动下载，耗时约2-5分钟）
python -c "from faster_whisper import WhisperModel; m = WhisperModel('medium', device='cpu', compute_type='int8', download_root=r'F:\stt-20250805\models'); print('DOWNLOAD COMPLETE')"

# 3. 写入配置（必须用Python写，禁止PowerShell Set-Content——会静默清空文件！）
#    注意：set.ini 不要加 [DEFAULT] section header！sts源码是逐行解析，不是configparser
python -c "
f=open(r'F:\stt-20250805\set.ini','w',encoding='utf-8')
f.write('; after update set, please restart the app\nweb_address=127.0.0.1:9977\nlang=\ndevtype=cuda\ncuda_com_type=int8\nbeam_size=5\nbest_of=5\nvad=true\ntemperature=0\ncondition_on_previous_text=false\ninitial_prompt_zh=\nmodel_list=tiny,tiny.en,base,base.en,small,small.en,medium,medium.en,large-v1,large-v2,large-v3,large-v3-turbo,distil-whisper-small.en,distil-whisper-medium.en,distil-whisper-large-v2,distil-whisper-large-v3,zh-plus/faster-whisper-large-v2-japanese-5k-steps\n')
f.close()
print('OK')
"

# 4. 杀掉旧进程（nssm restart不会杀旧进程！）
netstat -ano | findstr 9977  # 找PID
taskkill /PID <PID> /F

# 5. 启动（必须cd到工作目录，否则TemplateNotFound）
cd /d F:\stt-20250805 && start.exe

# 6. 验证
curl -s http://127.0.0.1:9977/ | findstr title
# 期望: <title data-cn="语音识别转文字" ...>
```

## set.ini 格式关键规则

sts源码 `stslib/cfg.py` 的 `parse_ini()` 函数是**逐行解析**的：
- 用 `encoding='utf-8'` 读取
- 跳过 `;` 开头的注释行和空行
- 按 `=` 分割 key=value（maxsplit=1）
- `true`/`false` 转布尔，纯数字转int，含逗号转list，其余转小写str

**不要加 `[DEFAULT]` section header**——这不是configparser格式，加了会导致程序解析出错、500 Internal Server Error。

**不要用PowerShell Set-Content写ini**——SSH远程执行时会静默清空文件。用Python的 `open().write()` 代替。

## 已知故障排查

### 500 Internal Server Error

1. **检查set.ini是否有 `[DEFAULT]` section header** → 删掉它！sts不是configparser格式
2. **检查set.ini是否被PowerShell清空** → 用Python重写
3. **检查编码** → 必须是utf-8（不是utf-8-sig/BOM）

### TemplateNotFound: index.html

start.exe必须在 `F:\stt-20250805\` 工作目录下运行：
```bash
# 正确
cd /d F:\stt-20250805 && start.exe
# 错误（工作目录不对）
F:\stt-20250805\start.exe
```

### 端口9977被占用 (WinError 10048)

```bash
netstat -ano | findstr 9977
taskkill /PID <PID> /F
```

NSSM restart/stop不会杀旧进程，必须手动taskkill。

### NSSM无法运行start.exe

PyInstaller打包的start.exe在Windows服务模式(Session 0)下启动后立即退出，NSSM状态始终SERVICE_STOPPED。**不要用NSSM管理sts**，改用：
- 开机自启脚本（startup文件夹放bat）
- 任务计划程序（schtasks）
- 或手动 `cd /d F:\stt-20250805 && start.exe`

### 模型加载后识别速度极慢

检查是否在用CPU而非GPU：
- set.ini 里 `devtype=cuda`（不是cpu）
- RTX 2060驱动已装（nvidia-smi确认）
- faster-whisper是CUDA版本（pip show faster-whisper显示有ctranslate2）
- cuda_com_type=int8（不是float32，float32占显存多一倍）

### 网页默认选了最差模型

HTML下拉框无 `selected` 属性，浏览器默认选第一个option即tiny。**每次打开页面都要手动切换到medium**。

## 已下载模型验证

```bash
dir F:\stt-20250805\models\ /b
# 期望看到: models--Systran--faster-whisper-tiny, -small, -medium
```

## STS API 编程集成

jianchang512/stt 的API非常简单，可直接在Python中调用：

```python
import requests

STT_API_URL = 'http://127.0.0.1:9977/api'

def stt_transcribe_file(file_path, language='zh', model='medium', response_format='srt', timeout=600):
    """调用STT API识别音视频文件"""
    with open(file_path, 'rb') as f:
        files = {'file': (os.path.basename(file_path), f)}
        data = {
            'language': language,        # zh/en/ja/ko/fr/de/ru/es
            'model': model,              # tiny/base/small/medium/large-v3/large-v3-turbo
            'response_format': response_format  # text/json/srt
        }
        r = requests.post(STT_API_URL, data=data, files=files, timeout=timeout)
        return r.json()
    # 返回: {'code': 0, 'msg': 'ok', 'data': '字幕内容字符串'}
    # 失败: {'code': -1, 'msg': '错误描述', 'data': None}
```

**超时建议**：根据文件大小动态调整，`timeout=max(600, int(file_size_mb * 30))`。

## STS Web UI v4（简化UI + 任务历史面板）

v4模板 = v3简化UI + 任务历史管理面板。已部署到 `F:\stt-20250805\templates\index.html`（19,765字节）。

**备份**：bak2=v3简化版(无任务历史)，bak3=原始版+任务历史混合(被覆盖前的错误版本)

**核心功能**：
- 拖拽上传 + 只有"上传"和"加入队列"两个按钮
- 固定配置：language=zh, model=medium, data_type=srt, switch=on
- 进度条 + 状态显示 + 完成后复制按钮 + 音频播放器 + 自动下载SRT
- **任务历史面板**：页面加载自动恢复、勾选/全选/批量删除/清空、查看结果弹窗+复制、处理中3秒自动刷新

**⚠️ 前端覆盖踩坑**：修改前端时，之前改版把简化UI覆盖成了原始版（带语言/模型/格式选择框的648行25KB版本）。**正确做法**：以简化版为基础合并新功能。修改前先确认当前版本：`<title>语音识别</title>` = 简化版，`<title data-cn="语音识别转文字">` = 原始版。

**⚠️ Windows项目不要在Linux端创建文件**：STT是Windows端项目，不要在Linux /tmp/创建文件再scp。直接在Windows端操作，或用base64+WriteAllBytes直接写入。

### v3模板设计要点

**核心变化**（相比原模板）：
- `pending_files` 列表改为全局 `rows{}` 对象，文件上传后永久保留，不会清空
- 每条记录独立 `status` + `progress` 字段（pending/queued/working/done/error）
- 进度通过 `/progressbar` API轮询（400ms间隔），实时更新进度条
- 识别完成后 fetch 结果文本存入 `resultText`，触发自动下载 + 显示复制按钮
- 底部状态栏汇总显示"识别中N  |  排队N  |  已完成N"

**模板文件**：`/home/simon/sts-v3.html`（Linux本地备份）

**部署流程**：
```bash
# 1. 本地准备好v3模板
B64=$(base64 -w0 /home/simon/sts-v3.html | tr -d '\n')

# 2. 传输到Windows
echo "$B64" | ssh Administrator@192.168.0.107 \
  'powershell -NoProfile -Command "[System.IO.File]::WriteAllBytes(\"F:\\stt-20250805\\templates\\index.html\", [System.Convert]::FromBase64String($input))"'

# 3. 验证字节数
ssh ... "(Get-Item F:\\stt-20250805\\templates\\index.html).Length"

# 4. 找start.exe的PID（注意：不能用 Get-Process -Name start！）
ssh ... "netstat -ano | findstr \":9977\""
# 输出: TCP 127.0.0.1:9977 0.0.0.0:0 LISTENING <PID>

# 5. 杀掉旧进程（nssm restart/start不会杀旧进程）
ssh ... "taskkill /PID <PID> /F"

# 6. 重启（必须指定WorkingDirectory）
ssh ... "Start-Process -FilePath 'F:\\stt-20250805\\start.exe' -WorkingDirectory 'F:\\stt-20250805'"

# 7. 验证
sleep 5 && ssh ... 'curl.exe -s http://127.0.0.1:9977/ | grep -o "file-row\|progress-wrap\|btn-copy"'
```

**关键代码片段（JS端）**：
```javascript
// 固定配置
var CFG = {
  language:     'zh',
  model:        'medium',
  data_type:    'srt',
  switch:       'on',       // 自动下载
  isIndependent: 'on'      // 独立导出
};

// 每上传一个文件 → 创建一行 → 立即入队
done: function(res) {
  var id = 'f' + (uidSeq++);
  rows[id] = { fname: res.msg, status: 'queued', progress: 0, resultText: '' };
  var field = Object.assign({}, CFG, {wav_name: rows[id].fname});
  taskQueue.push({ id: id, field: field });
  renderList();
  if (!isRunning) nextInQueue();
}
```

**注意事项**：
- layui upload 的 `choose` 回调**不清空** `pending_files`（原模板会清空，导致只能上传一批）
- `/progressbar` 返回 `code: 0, data: 0.0~1.0`，data=1时识别完成，需再调 `/process` 获取结果文本
- 复制按钮使用 `navigator.clipboard.writeText`（现代浏览器），fallback用 `execCommand('copy')`
- `autoDownload` 函数在识别完成后自动触发浏览器下载字幕文件（Blob URL方式）

### 踩坑：start.exe进程名不是"start"

在Windows上查找start.exe进程时，`Get-Process -Name start` **不生效**，因为可执行文件名是 `start.exe` 但进程名由PE头决定。**正确方法**：

```bash
# 查找占用9977端口的进程（最可靠）
netstat -ano | findstr ":9977"
# 输出: TCP 127.0.0.1:9977 0.0.0.0:0 LISTENING <PID>

# 然后
tasklist /FI "PID eq <PID>" /FO CSV
# 或直接
taskkill /PID <PID> /F
```
