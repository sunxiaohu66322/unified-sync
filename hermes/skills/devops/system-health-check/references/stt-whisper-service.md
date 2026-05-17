# STT Whisper 字幕导出服务 (9977)

faster-whisper 视频字幕导出服务，项目位于 `/mnt/hdd/projects/stt/`。

## 服务信息

| 项目 | 值 |
|------|-----|
| 端口 | 9977 |
| 类型 | Flask + gevent WSGI |
| 模型 | faster-whisper (GPU/CPU) |
| 配置 | `/mnt/hdd/projects/stt/set.ini` |
| 日志 | `/mnt/hdd/projects/stt/sts.log` |
| 数据目录 | `/mnt/hdd/projects/stt/static/tmp/` |

## systemd 服务

**服务文件**: `~/.config/systemd/user/stt-whisper.service`

```ini
[Unit]
Description=STT Whisper - 视频字幕导出服务 (faster-whisper, port 9977)
After=network.target

[Service]
Type=simple
WorkingDirectory=/mnt/hdd/projects/stt
ExecStart=/usr/bin/python3 start.py
Restart=always
RestartSec=10
TimeoutStopSec=60
Environment=PYTHONPATH=/home/simon/.local/lib/python3.12/site-packages:/home/simon/.hermes/hermes-agent/venv/lib/python3.12/site-packages
Environment=HOME=/home/simon
StandardOutput=append:/mnt/hdd/projects/stt/sts.log
StandardError=append:/mnt/hdd/projects/stt/sts.log

[Install]
WantedBy=default.target
```

## 关键坑：PYTHONPATH 双路径

该服务的依赖分散在两个 site-packages：

| 依赖 | 路径 |
|------|------|
| torch | `~/.local/lib/python3.12/site-packages/` |
| opencc | `~/.local/lib/python3.12/site-packages/` |
| gevent | `~/.hermes/hermes-agent/venv/lib/python3.12/site-packages/` |
| flask | `~/.hermes/hermes-agent/venv/lib/python3.12/site-packages/` |
| faster-whisper | `~/.hermes/hermes-agent/venv/lib/python3.12/site-packages/` |

**单路径不够，必须用冒号连接两个路径**：
```
PYTHONPATH=/home/simon/.local/lib/python3.12/site-packages:/home/simon/.hermes/hermes-agent/venv/lib/python3.12/site-packages
```

缺失 gevent 时报错：`ModuleNotFoundError: No module named 'gevent'`

## 健康检查

```bash
# 服务状态
systemctl --user status stt-whisper.service

# 端口监听
ss -tlnp | grep 9977

# API 测试
curl -s http://127.0.0.1:9977/tasks
# 正常返回: {"code":0,"data":[]}

# 首页测试
curl -s http://127.0.0.1:9977/ | head -5
# 正常返回: HTML 页面标题
```

## 常见故障

| 症状 | 原因 | 修复 |
|------|------|------|
| `ModuleNotFoundError: No module named 'gevent'` | gevent 未安装或 PYTHONPATH 不含 hermes venv | pip3 install gevent；确认 PYTHONPATH 含双路径 |
| `ModuleNotFoundError: No module named 'torch'` | torch 未安装或 PYTHONPATH 不含 ~/.local | pip3 install torch；确认 PYTHONPATH 含 ~/.local |
| 服务不监听 | gevent import 失败但服务未重启 | 重启: `systemctl --user restart stt-whisper.service` |
| /tmp/stt_original 消失 | /tmp 是 tmpfs，重启丢失数据 | 实际项目在 `/mnt/hdd/projects/stt/` |
| set.ini 中 devtype=cuda 但无 GPU | 误配或 CUDA 不可用 | 改为 `devtype=cpu` |
