# 鲁班守卫误判分析 2026-05-13

## 数据来源
- `~/.hermes/logs/luban-guard.jsonl` — 63次block事件
- `~/.hermes/logs/luban-system.jsonl` — SDK调用记录

## 守卫拦截统计

### 按工具分布
- terminal: 25次（最大误判源）
- write_file: 21次
- execute_code: 9次
- patch: 8次

### 按原因分布
- code_ext: 63次（100%，全部因为检测到代码文件扩展名）

### SDK成功率分析
- 5次SDK调用，1次成功（20%）
- 但实际只有2个独立任务，1个因路径错误失败
- 样本量太小，20%不具统计意义

## SDK失败根因

| # | 错误 | 耗时 | 类型 |
|---|------|------|------|
| 1 | `ResultMessage.subagent_results` 不存在 | 28.7s | SDK版本兼容性Bug |
| 2 | CLI exit=1 | 31.5s | CLI降级也失败 |
| 3 | `Working directory does not exist: D:\SimonApp\douyin-downloader` | 6ms | 跨节点路径错误 |
| 4 | `[Errno 2] No such file or directory` | 1ms | 同上降级也失败 |

**关键发现**: 5次SDK调用中3次是同一个任务的降级链（SDK→subprocess→delegate），实际只跑了2个独立任务。

## Terminal误判典型案例

### 1. SSH远程命令（应放行）
```
ssh Administrator@192.168.0.107 "powershell -Command \"[Convert]::ToBase64String([IO.File]::ReadAllBytes('D:\\SimonApp\\..."
```
路径在远程机器，本地不写文件，不应拦截。

### 2. heredoc写项目代码（应拦截）
```
cat > ~/doubao/doubao_client.py << 'ENDOFFILE'
```
直接写项目代码，正确拦截。

### 3. heredoc写鲁班自身代码（应放行——元Bug）
```
cat > /home/simon/.hermes/luban/luban_monitor.py << 'PYEOF'
```
守卫改守卫的元Bug场景，需要逃生舱。

### 4. base64传输（应放行）
```
echo 'IyEvdXNyL2Jpbi9lbnYgcHl0aG9uMwo...' > /tmp/xxx.py
```
base64编码传输到Windows，不是写代码。

### 5. /tmp临时文件（应放行）
```
cat > /tmp/douyin_downloader_modified.py << 'PYEOF'
```
临时文件，不是项目代码。

## 误判根因

terminal拦截的正则只看命令里有没有 `> xxx.py`、`cat > xxx.py`、`tee xxx.py`，**不管上下文**：

```python
# 当前拦截逻辑（过于粗暴）
for pat in (
    r"[>]\s*(\S+\.(?:py|js|ts|sh|go|rs|java|rb|php))",
    r"tee\s+(\S+\.(?:py|js|ts|sh|go|rs|java|rb|php))",
    r"cat\s*>\s*(\S+\.(?:py|js|ts|sh|go|rs|java|rb|php))",
):
    m = re.search(pat, cmd)
    if m:
        file_path = m.group(1)
        break
```

匹配到 `.py` 路径后直接进入拦截判断，没有考虑：
- 命令是否在远程执行（SSH）
- 文件是否是临时性质（/tmp）
- 是否是传输操作（base64/scp/cp/mv）
- 是否是守卫自身代码（元Bug）

## v7方案：上下文感知豁免

在匹配到.py路径后、return之前，增加5种上下文判断：

```python
# A1: SSH远程命令
if cmd.strip().startswith("ssh "):
    return None

# A2: 鲁班自身目录
hermes_internal = ["/home/simon/.hermes/luban/", "/home/simon/.hermes/hooks/",
                   "/home/simon/.hermes/hermes-agent/plugins/"]
for prefix in hermes_internal:
    if file_path.startswith(prefix):
        return None

# A3: /tmp临时文件（仅terminal工具）
if file_path.startswith("/tmp/"):
    return None

# A4: base64传输
if "base64" in cmd and ">" in cmd:
    return None

# A5: SCP/CP/MV命令
if cmd.strip().startswith(("scp ", "rsync ", "cp ", "mv ")):
    return None
```

预计可消除25次terminal误判中的~20次。
