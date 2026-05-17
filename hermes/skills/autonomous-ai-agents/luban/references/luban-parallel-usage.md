# 鲁班并行封装器 — 设计文档

## 背景

鲁班(v5)新增了`luban_parallel.py`，支持多任务并行执行，将3个独立任务的耗时从串行的15-30分钟压缩到5-10分钟（加速70%）。

## 核心设计

### 并行策略

```
多个独立代码任务 → LubanParallel.run()
  ├─ 检测文件交集（静态分析文件列表）
  ├─ 有交集 → 串行执行（避免写入冲突）
  └─ 无交集 → ThreadPoolExecutor并行(max_workers=N)
```

### Git Worktree隔离

对于有git仓库的项目，每个并行任务在独立的worktree分支上执行，完成后自动清理：

```
任务A → git worktree add luban-abc123 /path  → 执行 → git worktree remove
任务B → git worktree add luban-def456 /path  → 执行 → git worktree remove
任务C → (无git仓库) → 直接执行
```

### 文件交集检测

```python
# 伪代码
for task in tasks:
    files[task] = get_code_files(workdir)  # 静态扫描.py/.js/.go等
    
intersections = files[A] ∩ files[B]
if intersections:
    # 串行，避免写入冲突
```

## API使用

```python
from luban_parallel import LubanParallel

runner = LubanParallel(max_workers=3, use_worktree=True)
result = runner.run([
    {"task": "写用户模块", "workdir": "/path"},
    {"task": "写订单模块", "workdir": "/path"},
    {"task": "写支付模块", "workdir": "/path"},
])
```

返回结构：
```python
{
    "results": [...],           # 每个任务的结果
    "summary": {
        "total": 3,
        "success": 2,
        "failed": 1,
        "total_duration": 312.5,
        "parallel_time_saved_pct": 67,
        "output_dir": "/tmp/luban_parallel_xxx/"
    },
    "intersections": {"auth.py": [0, 1]},  # 文件交集
    "use_worktree": True
}
```

## CLI

```bash
python3 ~/.hermes/luban/luban_parallel.py \
  --tasks "写前端:/path1" "写后端:/path2" \
  --parallel 3 --output /tmp/results.json
```

## 已知限制

1. Worktree需要git仓库，非git项目串行
2. 文件交集只做静态分析，无法检测运行时依赖
3. 并行任务数量建议≤3（讯飞包月模型，无成本限制，但并发太高容易触发API限流）
