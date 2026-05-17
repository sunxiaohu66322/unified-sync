# 跨会话任务审计流程

当主人要求检查某日/某时段的未完成任务时，按以下流程执行。

## 触发条件

- 主人说"看看今天还有哪些任务没做完"
- 主人说"整理一下未完成的任务"
- 主机崩溃/断线后恢复，需要盘点中断的任务
- 主人说"接续"/"续跑"但不确定有哪些任务

## 执行流程

### 第1步：获取会话文件列表

```bash
cd ~/.hermes/sessions/
# 按日期过滤非cron会话，按文件大小排序（大文件=有实际工作）
ls -lS session_YYYYMMDD_*.json | grep -v cron_ | head -40
```

### 第2步：提取会话首条用户消息（主题识别）

```bash
cd ~/.hermes/sessions/
python3 << 'PYEOF'
import json, os, glob

sessions = []
for f in glob.glob('session_YYYYMMDD_*.json'):
    if 'cron_' in f:
        continue
    sz = os.path.getsize(f)
    if sz < 50000:  # 跳过小会话（<50KB基本是空壳）
        continue
    try:
        with open(f) as fh:
            d = json.load(fh)
        msgs = d.get('messages',[])
        first_user = ''
        for m in msgs:
            if m.get('role') == 'user':
                c = m.get('content','')
                if isinstance(c, list):
                    c = ' '.join([x.get('text','') for x in c if isinstance(x,dict)])
                first_user = c[:200]
                break
        sid = f.replace('session_','').replace('.json','')
        sessions.append((sid, sz, len(msgs), first_user))
    except:
        pass

sessions.sort(key=lambda x: -x[1])
for sid, sz, mc, fu in sessions:
    print(f"{sid} | {sz//1024}KB | {mc}msgs | {fu[:150]}")
PYEOF
```

### 第3步：按主题归类

根据首条用户消息的关键词，将会话归类到任务组。常见模式：

| 首条消息特征 | 归类方法 |
|-------------|---------|
| 包含"Resume this session with" | 是某个主任务的续跑子会话，提取`--resume`后的会话ID找到主会话 |
| 包含"进度？" | 是某个任务的进度查询，需通过session_search找到关联主会话 |
| 首条是完整任务描述 | 是主会话 |
| 以`[IMPORTANT: You are running as a scheduled cron job`开头 | 是cron会话，跳过 |

**关键**：同一任务可能产生大量子会话（续跑/进度查询），需要合并统计。以文件最大的那个会话为主会话。

### 第4步：用session_search获取详细摘要

对每个主会话，用session_search查询获取完整摘要：

```
session_search(query="任务关键词", limit=3)
```

摘要中通常包含"未完成"/"待处理"/"Unresolved"等段落，直接提取。

### 第5步：检查任务树持久化数据

```bash
# 活跃lineage文件
ls ~/.hermes/task_trees/*.json | grep -v lineage_ | grep -v archive

# 可见性状态
cat ~/.hermes/task_trees/.visibility_status.md

# 查看具体lineage内容
python3 -c "
import json, glob, os
base = os.path.expanduser('~/.hermes/task_trees/')
for f in glob.glob(os.path.join(base, '*.json')):
    if 'lineage_' in f or 'archive' in f:
        continue
    with open(f) as fh:
        d = json.load(fh)
    root = d.get('root_task', {})
    nodes = d.get('nodes', [])
    print(f'File: {os.path.basename(f)}')
    print(f'  Root: {root.get(\"title\",\"?\")} [{root.get(\"status\",\"?\")}]')
    print(f'  Nodes: {len(nodes)}')
    for n in nodes:
        print(f'    - {n.get(\"title\",\"?\")} [{n.get(\"status\",\"?\")}]')
"
```

**注意**：目前绝大多数lineage是空壳（仅1个根节点），实际任务进度需从会话摘要获取。

### 第6步：输出整理报告

**格式铁律**（主人2026-05-11纠正："太笼统了，原始任务和子任务都没标清楚，用大白话说这个任务是干什么的"）：

每个任务必须包含三部分：

```
### T1. 任务标题 — 进度XX%

- 对话ID: YYYYMMDD_HHMMSS_xxxxxx
- 关联子会话: [列出续跑/进度查询的子会话ID]

**大白话**: 用通俗语言说清楚"这个任务到底是干什么的"。
比如不要只写"WinRM修复"，要写"从Linux远程管Windows靠WinRM，
现在端口不通了管不了，等于远程操控断了"。

子任务:
  - [x] 诊断根因：HTTP.SYS URL ACL绑定失败
  - [x] 修复脚本已传到 C:\temp\fix_winrm.ps1
  - [ ] 卡住：SSH远程执行PowerShell脚本+号被bash吃掉
  - [ ] 需主人本地执行修复脚本

接续命令: hermes -c "续跑：任务简述+已完成+待做"
```

**已完成任务也要有大白话+子任务**，不能只写一行标题。

**反面教材**：
```
C1. WinRM修复 — 对话ID: xxx — 已完成
```
主人看了不知道这是干什么的。

**正面示范**：
```
C1. SSH连接老断的问题修复
- 对话ID: 20260510_002034_d8975a
- 大白话: 主人反映"做着做着就断了"。查出来是SSH没配保活心跳，
  空闲一会儿就断。服务端和客户端都加了心跳配置，现在不会断了。
- 子任务:
  - [x] 服务端: ClientAliveInterval=30秒
  - [x] 客户端: ServerAliveInterval=15秒
  - [x] 全局生效
```

**优先级建议**：
- P0: 基础设施问题（影响所有其他操作）
- P1: 业务关键任务
- P2: 改进类任务
- P3: 可关闭/信息查询类

## 常见陷阱

1. **不要只看文件大小**：大文件可能是反复"进度？"的空转会话，需要看实际内容
2. **续跑子会话要合并**：同一主任务可能产生5-10个子会话，不要重复计数
3. **cron会话要排除**：cron会话数量远多于用户会话，不参与任务统计
4. **50KB阈值**：小于50KB的会话通常是空壳或极简交互，可安全跳过
5. **session_search可能搜不到**：某些会话索引未建立，需要直接读JSON文件
6. **任务树lineage不可靠**：当前绝大多数lineage是空壳，实际进度以会话摘要为准
