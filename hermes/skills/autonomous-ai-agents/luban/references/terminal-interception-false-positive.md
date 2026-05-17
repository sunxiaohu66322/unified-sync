# Terminal拦截误伤分析 v2（2026-05-13更新）

## 发现背景

监控发现守卫63次block中25次是terminal拦截，大量并非「创建/修改代码文件」，而是SSH远程命令、base64传输、heredoc临时文件等。

## 误判模式分类（来自guard.jsonl实际数据）

### 模式1：执行已存在脚本（旧，已识别）
```bash
# 被拦截的命令（误拦）
cd ~/doubao && DISPLAY=:1 timeout 120 python3 doubao_client.py
cd ~/doubao && cp doubao_cookies.json doubao_cookies.json.bak
```
**问题**：命令行中出现 `.py` 扩展名 → 触发 code_ext 拦截，但只是执行不是写入。

### 模式2：SSH远程命令（新，2026-05-13发现）
```bash
ssh Administrator@192.168.0.107 "powershell -Command \"[Convert]::ToBase64String([IO.File]::ReadAllBytes('D:\\SimonApp\\xxx.py'))\""
```
**问题**：远程执行命令中包含`.py`路径，但本地不写文件。守卫正则匹配到`> xxx.py`或`xxx.py`就拦截。

### 模式3：base64传输（新，2026-05-13发现）
```bash
echo 'IyEvdXNyL2Jpbi9lbnYgcHl0aG9uMwo...' > /tmp/memory_web.py
```
**问题**：base64编码传输到远程机器，本地写的是临时中转文件。被`> xxx.py`正则匹配拦截。

### 模式4：heredoc临时文件（新，2026-05-13发现）
```bash
cat > /tmp/douyin_downloader_modified.py << 'PYEOF'
# 临时文件，待填充
PYEOF
```
**问题**：heredoc写临时文件，不是项目代码。被`cat > xxx.py`正则匹配拦截。

### 模式5：鲁班自身代码（元Bug，已知）
```bash
cat > /home/simon/.hermes/luban/luban_monitor.py << 'PYEOF'
```
**问题**：修改鲁班自身代码被鲁班守卫拦截——守卫改守卫的死循环。

### 模式6：真正写项目代码（正确拦截）
```bash
cat > ~/doubao/doubao_client.py << 'ENDOFFILE'
```
**这个应该拦截**——直接写项目代码文件，绕过鲁班。

## 根因

当前守卫对terminal的检测逻辑只看命令结构，不看上下文：
1. `> xxx.py` → 拦截（正确）
2. `cat > xxx.py` → 拦截（部分正确，部分误判）
3. `tee xxx.py` → 拦截（正确）
4. `python3 -c "open('x.py','w')..."` → 拦截（正确）

**缺失的上下文判断**：
- 命令是否是SSH远程执行？
- 目标文件是否在临时目录？
- 是否是base64传输？
- 是否是鲁班自身代码？

## 改进方案

### 方案A（推荐）：上下文感知拦截

在`_is_code_file_operation`的terminal分支中，匹配到`.py`后增加上下文判断：

```python
if file_path:
    # SSH远程命令豁免 — 远程执行，本地不写文件
    if cmd.strip().startswith("ssh "):
        return None
    # 鲁班自身目录豁免 — 守卫改守卫（元Bug逃生舱）
    if ".hermes/luban/" in file_path or ".hermes/hooks/" in file_path:
        return None
    # /tmp临时文件豁免（仅terminal工具）— 临时性质，不是项目代码
    if file_path.startswith("/tmp/"):
        return None
    # base64传输豁免 — 传输性质
    if "base64" in cmd and ">" in cmd:
        return None
```

### 方案B：区分「执行」vs「写入」

- `python3 script.py`（无重定向）→ 不拦
- `python3 -c "open('x.py','w')..."` → 拦截
- `python3 script.py > output.py` → 拦截（重定向输出到代码文件）

### 方案C：分级守卫策略（长期方向）

| 操作类型 | 守卫强度 | 说明 |
|---------|---------|------|
| 项目核心代码（/mnt/hdd/projects/等） | 🔴 硬拦截 | 必须走鲁班 |
| 鲁班自身代码（~/.hermes/luban/） | 🟡 软提示 | 提醒但允许 |
| 临时脚本（/tmp/） | 🟢 放行 | 临时性质 |
| 远程操作（SSH/WinRM） | 🟢 放行 | 本地不写文件 |
| 传输/部署（base64/scp） | 🟢 放行 | 传输性质 |

## 验证方法

```bash
# 检查terminal拦截分布
cat ~/.hermes/logs/luban-guard.jsonl | python3 -c "
import json, sys
from collections import Counter
blocks = [json.loads(l) for l in sys.stdin if 'block' in l]
terminals = [b for b in blocks if b.get('tool') == 'terminal']
print('Terminal blocks:', len(terminals))
for b in terminals[-10:]:
    print(b.get('ts','?')[:19], str(b.get('command_snippet',''))[:100])
"

# 修改后验证：确保真正写项目代码仍被拦截
# 测试命令：cat > ~/doubao/test.py << 'EOF' → 应被拦截
# 测试命令：ssh user@host "cat xxx.py" → 应放行
# 测试命令：cat > /tmp/test.py << 'EOF' → 应放行
```

## 相关日志

- `~/.hermes/logs/luban-guard.jsonl` 中 `tool=terminal` 的 block 事件
- 2026-05-12 16:10-16:25 时段：连续4次terminal拦截全是豆包Playwright测试命令
- 2026-05-13 00:12-00:40 时段：连续terminal拦截含heredoc和SSH命令
