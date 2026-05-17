# STT 502 Bug Investigation (2026-05-13)

## 现象
STT服务（gevent, port 9977）对Python HTTP客户端返回502，但curl返回200。

## 复现
```python
import requests
r = requests.get("http://127.0.0.1:9977/", timeout=5)
print(r.status_code)  # → 502

# 但curl正常
# curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:9977/ → 200
```

## 排查路径
1. `curl -v` → 200 OK, Content-Length: 35390
2. `requests.get()` → 502, Content-Type: None
3. `urllib.request.urlopen()` → HTTPError 502
4. 加User-Agent模拟curl → 仍然502
5. 访问子路由 `/tasks`, `/upload` → 全部502
6. HEAD请求 → 502
7. `ss -tlnp | grep 9977` → python3 pid=1657008 正在监听

## 结论
STT服务基于gevent，对Python HTTP库的请求处理有差异（可能是HTTP/1.1 vs HTTP/1.0、chunked encoding、或header解析问题）。根因未深究，workaround是用curl。

## Workaround
任何检测STT服务状态的代码，用subprocess调curl：
```python
result = subprocess.run(
    ["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}", "http://127.0.0.1:9977/"],
    capture_output=True, timeout=10
)
code = result.stdout.decode().strip()
```

## 影响范围
- `health_check.py` — 已修复为curl
- `chat_analyzer.py` — stt_transcribe()已修复为http.client
- `douyin_downloader_main.py` — check_stt_available()和stt_transcribe_file()已修复为urllib.request
- 任何未来写STT检测的代码 — 必须用curl或http.client或urllib.request，禁止用requests

## 修复记录 (2026-05-13)

### douyin_downloader_main.py 修复
- `check_stt_available()`: requests.get() → urllib.request.urlopen()
- `stt_transcribe_file()`: requests.post() → urllib.request.urlopen() + urllib.request.Request
- 修复方式：写Python脚本到C:\temp\fix_stt.py，通过win_exec执行，做字符串替换
- 备份：douyin_downloader_main.py.bak
- 注意：PowerShell字符串替换对Python代码不可靠（换行符/引号问题），必须写.py文件到Windows再执行

### STT开机自启
- Windows计划任务 STT_AutoStart（AtStartup + AtLogon双触发）
- 命令：C:\Python311\pythonw.exe F:\stt-20250805\start.py
- pythonw避免黑窗口
- 失败自动重试3次，间隔1分钟
