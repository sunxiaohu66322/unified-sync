# 视频文件批量转移脚本模板

## 概述

将视频作品目录下的字幕txt和视频mp4按分类JSON转移到4个子目录。
适用于SSH远程操作Windows，用base64编码绕过中文路径和变量转义问题。

## 步骤

### 1. 生成ID->分类映射JSON

```python
import json

with open('/tmp/video_classification.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

id_to_cat = {}
for cat, items in data['classification'].items():
    for item in items:
        id_to_cat[item['id']] = cat

with open('/tmp/id_cat_map.json', 'w', encoding='utf-8') as f:
    json.dump(id_to_cat, f, ensure_ascii=False)
```

### 2. 传映射文件到Windows

```bash
scp /tmp/id_cat_map.json administrator@192.168.0.107:C:/Users/Administrator/id_cat_map.json
```

### 3. 生成base64编码的转移脚本

```python
import base64

script = '''
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$base = 'G:\\江湖下载包\\我的收藏作品\\视频作品'
$mapFile = 'C:\\Users\\Administrator\\id_cat_map.json'
$json = Get-Content $mapFile -Raw -Encoding UTF8
$idMap = ConvertFrom-Json $json
$ht = @{}
$idMap.PSObject.Properties | ForEach-Object { $ht[$_.Name] = $_.Value }
Write-Output "Loaded $($ht.Count) ID mappings"

$cats = @('1_OpenClaw优化', '2_Hermes优化', '3_未来提升', '4_过时')
foreach ($cat in $cats) {
    $dir = Join-Path $base $cat
    if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null; Write-Output "Created: $dir" }
    else { Write-Output "Exists: $dir" }
}

$moved = 0; $skipped = 0; $noId = 0; $errors = 0
$files = Get-ChildItem $base -File
Write-Output "Total files in base: $($files.Count)"

foreach ($f in $files) {
    if ($f.BaseName -match '^(\\d{15,})') {
        $vid = $Matches[1]
        if ($ht.ContainsKey($vid)) {
            $cat = $ht[$vid]
            $dest = Join-Path $base $cat
            try {
                Copy-Item -LiteralPath $f.FullName -Destination $dest -Force
                Remove-Item -LiteralPath $f.FullName -Force -ErrorAction SilentlyContinue
                $moved++
            } catch {
                $errors++
                Write-Output "ERROR moving $($f.Name): $_"
            }
        } else { $skipped++ }
    } else { $noId++ }
}

Write-Output ""
Write-Output "=== RESULTS ==="
Write-Output "Moved: $moved"
Write-Output "Skipped (no category): $skipped"
Write-Output "No ID in name: $noId"
Write-Output "Errors: $errors"

Write-Output ""
Write-Output "=== FILES PER CATEGORY ==="
foreach ($cat in $cats) {
    $dir = Join-Path $base $cat
    $count = (Get-ChildItem $dir -File).Count
    Write-Output "$cat : $count files"
}
'''

b64 = base64.b64encode(script.encode('utf-16-le')).decode('ascii')
with open('/tmp/move_b64.txt', 'w') as f:
    f.write(b64)
```

### 4. 执行转移

```bash
B64=$(cat /tmp/move_b64.txt)
ssh administrator@192.168.0.107 "powershell -EncodedCommand $B64" 2>&1
```

### 5. 处理残留文件

被进程锁住或特殊字符导致Move失败的文件，用通配符匹配 + Copy+Remove：

```python
script = '''
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$base = 'G:\\江湖下载包\\我的收藏作品\\视频作品'
$f = Get-ChildItem $base -File | Where-Object { $_.Name -like '视频ID前缀*' }
if ($f) {
    Copy-Item -LiteralPath $f.FullName -Destination (Join-Path $base '目标分类') -Force
    Remove-Item -LiteralPath $f.FullName -Force -ErrorAction SilentlyContinue
    Write-Output "Done"
}
'''
```

## 关键注意事项

- **必须用 -LiteralPath**：-Path 会对 `[`、`]`、`#` 做通配符展开
- **Copy-Item目标只传目录**：不要拼完整目标文件名，Join-Path不支持3个位置参数
- **mp4可能被锁**：下载器正在写时Copy成功但Remove失败，这是正常的
- **base64编码用UTF-16LE**：PowerShell -EncodedCommand 要求UTF-16LE编码的base64
