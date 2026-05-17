---
name: sysarchive
description: 系统配置存档与回滚——snap.sh增量快照+rollback.sh回滚+archive-viewer Web UI。git版本化的配置文件备份系统，覆盖Hermes/Docker/n8n/脚本等所有个性化配置。
version: 1.0
---

# 系统存档（太史令）— snap.sh + rollback.sh + archive-viewer

1号Linux上的配置文件增量存档系统。基于git版本控制，rsync同步配置文件，Web UI查看历史和回滚。

## 触发条件

- 用户提到"存档"、"太史令"、"sysarchive"、"snap"、"回档"、"回滚配置"
- 需要恢复某个配置文件到之前的状态
- 需要查看配置变更历史
- 系统配置大改前需要先存档

## 系统架构

```
~/.sysarchive/
├── snap.sh              ← 存档脚本（major大存档/minor小存档/hook自动）
├── rollback.sh          ← 回滚脚本（按git commit hash恢复）
├── archive-viewer/
│   └── server.py        ← Web UI (端口19012, Python http.server)
├── configs/             ← 配置文件镜像（rsync --delete同步）
│   ├── hermes/          ← config.yaml, .env, skills/, plugins/
│   ├── system/          ← .bashrc, .profile
│   ├── docker/          ← docker-compose.yml等
│   ├── n8n-stack/       ← n8n数据
│   ├── scripts/         ← 各种自定义脚本
│   ├── openclaw/        ← OpenClaw配置
│   ├── port-registry/   ← 端口管理配置
│   ├── dugong/          ← 督工配置
│   ├── knowledge/       ← 知识库配置
│   ├── codepilot/       ← CodePilot配置
│   └── ticktick/        ← 滴答清单配置
├── manifests/           ← 每次存档的文件清单(CSV)
├── archives/            ← (预留，当前未使用)
├── .git/                ← git版本历史
├── snap.log             ← 存档操作日志
└── README.md
```

## 日常操作

### 手动存档
```bash
# 大存档（完整快照，含n8n数据卷备份）
~/.sysarchive/snap.sh major

# 小存档（记录单个变更，排除大型二进制文件）
~/.sysarchive/snap.sh minor "备注信息"

# Git hook自动调用
~/.sysarchive/snap.sh hook /path/to/changed/file
```

### 手动回滚
```bash
# 交互式回滚（列出文件让你选择）
~/.sysarchive/rollback.sh <commit-hash>

# 查看某个commit的变更
cd ~/.sysarchive && git show <hash> --stat
```

### Web UI
- URL: http://192.168.0.194:19012/
- systemd service: `archive-viewer.service` (user scope, enabled)
- 重启: `systemctl --user restart archive-viewer`

API端点:
| 端点 | 方法 | 功能 |
|------|------|------|
| `/` | GET | Web UI页面 |
| `/api/commits` | GET | git commit列表 |
| `/api/commit/<hash>` | GET | 单个commit详情(含文件列表) |
| `/api/diff/<hash_a>/<hash_b>` | GET | 两个commit间的diff |
| `/api/stats` | GET | 仓库统计信息 |
| `/api/snapshot` | POST | 触发存档 `{"type":"minor","note":"备注"}` |
| `/api/rollback` | POST | 触发回滚 `{"hash":"commit-hash"}` |

## 定时任务

```bash
# crontab -l | grep snap
0 9,21 * * * ~/.sysarchive/snap.sh major >> ~/.sysarchive/snap.log 2>&1
```

每天9:00和21:00自动大存档。

## 与爱马仕存档v3的关系（已整合）

| 维度 | sysarchive (snap.sh) | 爱马仕存档v3 (hermes_archive_v3.sh) |
|------|---------------------|-------------------------------------|
| 机制 | rsync + git增量 | tar.gz全量压缩 |
| 范围 | 配置文件+脚本 | 整个~/.hermes/ (330MB+) |
| 频率 | 每天2次 | 每天2次 |
| 回滚 | git精确到文件 | 整目录解压覆盖 |
| Web UI | 有(19012) ✅ 运行中 | 无 |
| 存储 | ~/.sysarchive/ (git) | /mnt/court_archive/ + /mnt/hdd/ |

两套互补：sysarchive管配置粒度回滚，hermes_archive_v3管灾难恢复。

**⚠️ 端口19012归属**：用户要求19012端口跑的是**太史令2.0**（`~/.hermes/hermes_archive_ui/server.py`，Flask），不是archive-viewer。systemd service: `hermes-archive-ui.service` (user scope)。
- `archive-viewer`（`~/.sysarchive/archive-viewer/server.py`，http.server）是上一个session误创建的，用户不喜欢其界面风格
- 如果archive-viewer的service也在运行，需先停掉：`systemctl --user stop archive-viewer.service`
- 确保只启动 `hermes-archive-ui`：`systemctl --user start hermes-archive-ui.service`

**⚠️ 双cron并存**：当前crontab中两套存档都在运行：
```
0 0,12 * * * ~/.hermes/scripts/hermes_archive_v3.sh backup  # 全量tar.gz
0 9,21 * * * ~/.sysarchive/snap.sh major                     # 增量git
```
两套不冲突，可并存。v3管灾难恢复（全量），sysarchive管配置回滚（增量）。

## 陷阱与注意事项

1. **snap.sh用rsync --delete** — 存档目录与源完全一致，源文件删除后存档也会删除（但git历史保留）
2. **rollback.sh回滚是覆盖操作** — 回滚前当前状态不会自动保存，建议先 `snap.sh minor "回滚前保存"`
3. **Web UI端口19012** — 已解决：只有archive-viewer在运行（systemd user service），hermes_archive_ui已停用。不要同时启动两者
4. **archive-viewer用系统python3** — 不依赖venv，纯标准库(http.server)
5. **git仓库会增长** — 长期运行后.git目录可能很大，必要时 `git gc --aggressive`

## 验证存档系统健康

```bash
# 检查service状态
systemctl --user status archive-viewer

# 检查最近存档时间
tail -5 ~/.sysarchive/snap.log

# 检查git历史
cd ~/.sysarchive && git log --oneline -5

# 检查Web UI
curl -s http://localhost:19012/api/stats | python3 -m json.tool
```
