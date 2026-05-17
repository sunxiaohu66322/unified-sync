---
name: video-collection-classifier
description: 批量分类抖音收藏视频——读取字幕/标题元数据，按内容领域智能归类，生成分类报告和转移计划
version: 1.0
trigger: 用户要求对下载的视频/字幕文件做内容分类、整理、归档、转移或清理时
---

# 视频收藏批量分类器

将抖音收藏视频按字幕/标题内容智能分类，生成分类报告，待确认后执行转移/删除。

## 适用场景

- 用户有一批抖音收藏视频（带字幕txt文件），需要按内容价值分类
- 视频持续下载中，需要增量分类
- 分类后需要转移文件到对应目录或删除过时内容

## 核心原则

**只识别字幕文件，连带视频一起转移。** 字幕txt是分类的唯一依据（标题+内容），视频mp4只是跟着同名字幕走。不要试图单独识别视频文件。

## 标准流程

### 1. 扫描远程目录（推荐：base64编码脚本方案）

视频文件在3号Windows，通过SSH操作。**直接在SSH命令行内写PowerShell变量会出各种转义问题**，推荐用base64编码方案：

```python
# 在Linux端生成base64编码的PS1脚本
import base64
script = '''
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$base = 'G:\\江湖下载包\\我的收藏作品\\视频作品'
$txtFiles = Get-ChildItem $base -Filter '*.txt' -File
Write-Output "TOTAL_TXT:$($txtFiles.Count)"
foreach ($f in $txtFiles) {
    $content = Get-Content $f.FullName -Encoding UTF8 -TotalCount 5 -ErrorAction SilentlyContinue
    $firstLine = if ($content) { $content[0] } else { '' }
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($firstLine)
    $b64 = [Convert]::ToBase64String($bytes)
    Write-Output "$($f.BaseName)|$($f.Length)|$b64"
}
'''
b64 = base64.b64encode(script.encode('utf-16-le')).decode('ascii')
# 然后执行: ssh administrator@192.168.0.107 "powershell -EncodedCommand $B64"
```

**踩坑**：
- PowerShell默认GBK编码，中文乱码。必须加 `[Console]::OutputEncoding = [System.Text.Encoding]::UTF8`
- SSH中 `$` 变量被bash吃掉，`$_.Name` 转义 `\$_.Name` 也不可靠。**用 `powershell -EncodedCommand` 是唯一可靠方案**
- win-tools MCP可能因ClosedResourceError被circuit breaker阻断，SSH是可靠fallback
- **SCP不能传中文路径文件**：`scp file administrator@192.168.0.107:"G:\\江湖下载包\\..."` 会乱码。先复制到 `C:\Users\Administrator\` 再scp

### 2. 读取字幕内容

字幕txt文件通常只有1-2行（标题+描述），直接从标题即可判断内容，无需逐个读取正文。扫描时用base64编码标题内容传回Linux端解码，避免SSH中文编码问题。

如需读取正文验证（注意老版PowerShell不支持 `-Encoding UTF8` 参数，用 `-ReadCount` 替代）：
```bash
ssh administrator@192.168.0.107 "powershell -Command \"[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; Get-Content 'G:\\路径\\文件.txt' -TotalCount 30\""
```

### 3. 关键词分类规则

分类优先级：**先排除过时 → 再匹配Hermes → 再匹配OpenClaw → 再匹配未来提升 → 兜底归入未来提升**

#### 类别1: OpenClaw Code优化
核心关键词（任一匹配即归入）：
- 工具名：`openclaw`, `龙虾`, `养虾`, `训虾`, `qclaw`, `claude code`, `claudecode`, `codex`, `vibecoding`, `vibe coding`
- 生态项目：`gstack`, `openwolf`, `gsd`, `ralph`, `darwin-skill`, `superpowers`, `oh-my-claudecode`, `omc`, `everything claude`, `browser harness`, `ui-ux-pro-max`
- 技能相关：`skillcreator`, `agent-skills`, `女娲skill`, `skillhub`, `impeccable`, `spec模式`, `plan mode`
- 配置优化：`claude.*配置`, `claude.*优化`, `claude.*省钱`, `claude.*token`, `claude.*插件`, `claude.*技能`
- 工作流：`agent teams`, `worktree`, `symphony`, `page agent`

#### 类别2: Hermes系统优化
严格匹配——标题明确提到Hermes/爱马仕：
- `hermes`, `爱马仕`（大小写不敏感）

#### 类别3: 未来提升有用
通用AI知识、开源工具、电商相关：
- 架构：`mcp`, `agent架构`, `多agent`, `多智能体`, `agent通信`, `agent协作`
- 工具：`obsidian`, `第二大脑`, `知识管理`, `notebooklm`, `浏览器自动化`, `playwright`
- 模型：`deepseek`, `gemini`, `大模型`, `模型部署`, `本地部署`
- 电商：`跨境电商`, `电商agent`, `抖店`, `电商运营`
- 方法论：`提示词`, `tdd`, `架构思维`, `代码审查`
- 开源：`开源项目`, `github`, `工作流`

#### 类别4: 完全过时
与工作完全无关：
- 游戏：`switch游戏`, `笼中窥梦`, `单机游戏`, `火炬之光`
- 生活：`早餐`, `不开火美食`, `鱼营养`, `阿尔茨海默`
- 教育：`家庭教育`, `试卷分析`, `长篇小说`
- 无内容：`无标题追加`
- 无价值：`ai率降重`, `小米mimo`

### 4. 生成分类报告

输出JSON + Markdown报告，传到Windows供主人审阅：

```bash
# 传到Windows
scp /tmp/video_classification.json /tmp/video_classification_report.md administrator@192.168.0.107:"G:\\江湖下载包\\我的收藏作品\\"
```

报告格式：
- 统计概览（每类数量）
- 每类列出：序号、视频ID、标题摘要、判断依据
- 明确告知：**等主人确认后再执行转移/删除**

### 5. 确认后执行转移/删除

**必须等主人明确确认后才能执行！** 转移/删除是不可逆操作。

转移方案（按类别建子目录）：
```
G:\江湖下载包\我的收藏作品\视频作品\
  ├── 1_OpenClaw优化\
  ├── 2_Hermes优化\
  ├── 3_未来提升\
  └── 4_过时\  （确认后删除）
```

**转移执行方案（推荐：JSON映射 + base64编码脚本）**

1. 在Linux端生成 `id_cat_map.json`（视频ID -> 分类目录的映射）
2. scp到 `C:\Users\Administrator\id_cat_map.json`
3. 用base64编码的PowerShell脚本执行转移：

```powershell
# 脚本核心逻辑（需base64编码后通过 -EncodedCommand 执行）
$base = 'G:\江湖下载包\我的收藏作品\视频作品'
$mapFile = 'C:\Users\Administrator\id_cat_map.json'
$json = Get-Content $mapFile -Raw -Encoding UTF8
$idMap = ConvertFrom-Json $json
$ht = @{}
$idMap.PSObject.Properties | ForEach-Object { $ht[$_.Name] = $_.Value }

# 创建分类目录
$cats = @('1_OpenClaw优化', '2_Hermes优化', '3_未来提升', '4_过时')
foreach ($cat in $cats) {
    $dir = Join-Path $base $cat
    if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
}

# 按文件名开头的数字ID匹配分类，移动文件
$files = Get-ChildItem $base -File
foreach ($f in $files) {
    if ($f.BaseName -match '^(\d{15,})') {
        $vid = $Matches[1]
        if ($ht.ContainsKey($vid)) {
            $cat = $ht[$vid]
            $dest = Join-Path $base $cat
            # 用 -LiteralPath 避免特殊字符问题
            Copy-Item -LiteralPath $f.FullName -Destination $dest -Force
            Remove-Item -LiteralPath $f.FullName -Force -ErrorAction SilentlyContinue
        }
    }
}
```

**转移踩坑**：
- **Move-Item对特殊字符文件名不可靠**：文件名含emoji（🀄️、🔗）、特殊符号（｜）时，Move-Item可能静默失败。用 `Copy-Item -LiteralPath` + `Remove-Item -LiteralPath` 替代
- **Join-Path不接受3个位置参数**：`Join-Path $base $subdir $filename` 会报错。Copy-Item目标只传目录路径即可，自动保留文件名
- **-LiteralPath是必须的**：`-Path` 参数对 `[`、`]`、`#` 等字符会做通配符展开，导致找不到文件
- **mp4可能被下载器锁住**：正在写入的mp4文件无法Move/Delete，但Copy可以。先Copy过去，原文件等下载器释放后再删
- **残留文件用通配符匹配**：`Get-ChildItem $base -File | Where-Object { $_.Name -like '7477143645481602356*' }` 比直接拼路径更可靠

## 增量分类

视频持续下载时，记录已分类的文件ID，新文件只做增量分类：

```python
# 读取已分类ID集合
with open('/tmp/classified_ids.txt') as f:
    done = set(f.read().splitlines())
# 只处理新文件
new_files = [f for f in all_files if extract_id(f) not in done]
```

## 持续下载场景：定时刷新

视频持续下载时，用户可能要求每隔N小时自动扫描一次。使用cronjob实现：

```
hermes cronjob create --name "视频分类第N轮刷新" --schedule "2h"
```

每轮cronjob prompt应包含：
1. SSH扫描txt文件数量，与上一轮对比
2. 有新增 → 重新导出标题 → 跑分类脚本 → 生成报告 → scp上传
3. 无新增 → 报告"无新增"
4. 最后一轮带总结统计

典型安排：2h / 4h / 6h 三轮，覆盖夜间下载，早上7-8点查看结果。

**关键**：每轮prompt要写明完整的SSH命令格式和编码处理，因为cronjob是新会话没有上下文。

## 踩坑记录

1. **PowerShell中文编码**：必须 `[Console]::OutputEncoding = [System.Text.Encoding]::UTF8`，否则中文乱码
2. **SSH变量转义不可靠**：PowerShell的 `$_` 在bash中被吃掉，`\$_.Name` 转义也不稳定。**唯一可靠方案：`powershell -EncodedCommand` + base64(UTF-16LE)**
3. **win-tools MCP circuit breaker**：ClosedResourceError后MCP被禁用，SSH是可靠fallback
4. **分类宁可多保留**：无法明确分类的归入"未来提升"，不要轻易判过时
5. **Hermes优先于OpenClaw**：标题同时提到两者时，Hermes分类更精准（Hermes用户更少，匹配更特异）
6. **字幕文件只有标题**：抖音下载的字幕txt通常只有1行标题+描述，不需要逐行读取内容
7. **全量重跑比增量更简单**：字幕文件数量在500级别时，全量重新分类只需几秒，比维护增量逻辑更可靠。每次cronjob直接全量重跑即可
8. **scp不能传中文路径**：`scp file administrator@192.168.0.107:"G:\\江湖下载包\\..."` 中文乱码。先 `Copy-Item` 到 `C:\Users\Administrator\` 再scp
9. **只识别字幕，视频跟着走**：分类依据只有字幕txt内容，视频mp4按同名字幕的分类结果一起转移
10. **Move-Item对特殊字符不可靠**：文件名含emoji/特殊符号时用 `Copy-Item -LiteralPath` + `Remove-Item -LiteralPath` 替代
11. **Join-Path最多2个位置参数**：传3个会报ParameterBindingException，Copy-Item目标只传目录即可
12. **mp4文件锁**：下载器正在写入的mp4无法删除，Copy成功但Remove失败，等进程释放后再清理
13. **残留文件用通配符**：`Where-Object { $_.Name -like 'ID前缀*' }` 比拼完整路径更可靠

## 输出文件

- `video_classification.json` — 机器可读分类结果（含视频ID、标题、分类）
- `video_classification_report.md` — 人类可读Markdown报告

## 附带脚本

- [classify_videos.py](scripts/classify_videos.py) — 完整分类脚本，读取 `/tmp/video_titles.txt` 输出 `/tmp/video_classification.json`
- [gen_report.py](scripts/gen_report.py) — 报告生成脚本，读取JSON输出Markdown报告
- [transfer-script-template.md](references/transfer-script-template.md) — 批量转移脚本模板，含base64编码方案和Copy+Remove替代Move的完整流程
