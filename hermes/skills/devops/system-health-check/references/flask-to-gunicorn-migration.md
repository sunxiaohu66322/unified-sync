# Flask→Gunicorn 迁移指南 & PORT_GUARD 防火墙

## 问题模式：端口LISTEN但连接被拒

当 `ss -tlnp` 显示端口在LISTEN但 `curl 127.0.0.1:<PORT>` 返回 Connection refused，
首先检查 iptables PORT_GUARD 链：

```bash
sudo iptables -L PORT_GUARD -n | grep <PORT>
```

如果不在白名单中，端口被REJECT规则拦截。这是1号节点的标准防火墙配置。

## Flask 开发服务器不适合生产

Flask 内置 `app.run()` 的问题：
- 单线程，一个慢请求阻塞所有其他请求
- 容易卡死（进程在但不再响应）
- 无worker重启机制，内存泄漏无法自愈
- 官方明确警告："Do not use in a production deployment"

## 迁移到 Gunicorn 的步骤

### 1. 创建 venv（系统Python是externally-managed）

```bash
python3 -m venv /path/to/app/venv
/path/to/app/venv/bin/pip install flask gunicorn
```

### 2. 创建 wsgi.py 入口

```python
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from server import app, _start_scheduler
# 启动调度器等需要在worker中初始化的组件
_start_scheduler()
```

### 3. 创建 gunicorn.conf.py

```python
bind = "0.0.0.0:19012"
workers = 1          # 单worker避免git操作冲突
worker_class = "gthread"
threads = 4
timeout = 60
preload_app = False   # 让worker独立加载，调度器在worker中启动
max_requests = 2000   # 防内存泄漏，自动重启worker
max_requests_jitter = 100
worker_tmp_dir = "/dev/shm"
accesslog = "/path/to/access.log"
errorlog = "/path/to/gunicorn.log"
loglevel = "info"
```

### 4. 调度器在 gunicorn 中的处理

Threading.Timer 等后台线程需要在 worker 进程中启动，不能在 master 中。
使用 `post_worker_init` hook：

```python
# gunicorn.conf.py 中
def post_worker_init(worker):
    from server import _start_scheduler
    _start_scheduler()
    worker.log.info("调度器已在worker中启动")
```

注意：`_save_timer.is_alive()` 在 gunicorn worker 中可能不可靠，
改用 `_next_save_str` 等业务字段判断调度器状态。

### 5. 更新 systemd service

```ini
[Service]
Type=notify
ExecStart=/path/to/venv/bin/gunicorn --config gunicorn.conf.py wsgi:app
ExecStartPre=/bin/test -f /path/to/server.py
Restart=on-failure
RestartSec=10
StartLimitIntervalSec=300
StartLimitBurst=5    # 防止疯狂重启（之前8848次！）
LimitNOFILE=65536
KillSignal=SIGTERM
TimeoutStopSec=30
```

关键改进：
- `Restart=on-failure` 而非 `always`（正常停止不重启）
- `StartLimitBurst=5` 限制5分钟内最多重启5次
- `ExecStartPre` 检查文件存在

### 6. 添加健康检查端点

```python
@app.route("/api/health")
def health_check():
    checks = {"status": "ok", "timestamp": ...}
    ok, out = run_git("rev-parse", "--git-dir")
    checks["git"] = "ok" if ok else f"error: {out[:80]}"
    checks["scheduler"] = "running" if _next_save_str else "stopped"
    return jsonify(checks), 200 if checks["git"] == "ok" else 503
```

### 7. Git index.lock 自动清理

```python
def run_git(*args):
    if args and args[0] in ("add", "commit", "reset", "checkout", "merge"):
        lock_file = os.path.join(HERMES_HOME, ".git", "index.lock")
        if os.path.exists(lock_file):
            try: os.remove(lock_file)
            except OSError: pass
    # ... 原有逻辑
```

## 防火墙操作速查

```bash
# 查看当前白名单
sudo iptables -L PORT_GUARD -n --line-numbers

# 添加端口（在REJECT规则之前）
sudo iptables -I PORT_GUARD <LINE_NUM> -p tcp --dport <PORT> -j ACCEPT
sudo iptables -I PORT_GUARD <LINE_NUM> -p udp --dport <PORT> -j ACCEPT

# 持久化
sudo sh -c 'iptables-save > /etc/iptables/rules.v4'

# 验证持久化
grep <PORT> /etc/iptables/rules.v4
```

## hermes-archive 服务详情

- 路径: `/home/simon/.hermes/hermes_archive_ui/`
- 端口: 19012
- venv: `/home/simon/.hermes/hermes_archive_ui/venv/`
- systemd: `hermes-archive.service`
- 健康检查: `GET /api/health`
- Git仓库: `/home/simon/.hermes/`（存档=git commit）
- 备份目录: `/mnt/court_archive/hermes_backups/`（物理快照=tar.gz，3天/6份自动清理）
- J盘异地备份: `3号 J:\hermes-saves\physical\`（backup.sh自动scp同步，保留6份）
- 旧目录 `/data/hdd/hermes_archive/` 已废弃清理

## SSH备份同步到Windows（异地容灾）

backup.sh 中通过 scp 同步物理备份到3号Windows J盘：

```bash
# 同步最新备份
scp -i "$WIN3_KEY" -o StrictHostKeyChecking=no -o ConnectTimeout=10 \
    "${BACKUP_DIR}/${BACKUP_NAME}" \
    "Administrator@192.168.0.107:J:\\hermes-saves\\physical\\${BACKUP_NAME}"

# 清理3号旧备份（PowerShell，保留6份）
ssh -i "$WIN3_KEY" -o StrictHostKeyChecking=no Administrator@192.168.0.107 \
    "powershell -Command \"Get-ChildItem 'J:\hermes-saves\physical\hermes_backup_*.tar.gz' | Sort-Object LastWriteTime -Descending | Select-Object -Skip 6 | Remove-Item -Force\""
```

注意：Windows cmd.exe的`for /f`通过SSH执行有语法问题，用PowerShell替代。
- 调度器: 每小时自动git commit
