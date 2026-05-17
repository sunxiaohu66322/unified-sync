# 资产归档避坑指南

## 已知踩坑

### 1. MD文件写入被截断

**现象**: `write_file`写入详情MD时，文件只有部分内容（操作被截断）。

**原因**: 写入内容太大（>20KB）且多步骤操作可能被截断。

**解决**: 使用`execute_code`直接写文件：
```python
content = open('/path/to/file.md', 'w', encoding='utf-8')
content.write(large_content_string)
content.close()
# 验证
with open('/path/to/file.md', 'r') as f:
    print(f"行数: {len(f.readlines())}")
```

---

### 2. 从Windows拉取源码编码问题

**问题**: `ssh powershell Get-Content file.py` 返回乱码（GBK干扰UTF-8）。

**解决**: 用base64绕过：
```bash
# Windows端转base64
ssh administrator@host "powershell -Command \"[Convert]::ToBase64String([System.IO.File]::ReadAllBytes('C:\\path\\file.py'))\"" > b64.txt

# Linux端解码
python3 -c "import base64; open('file.py','wb').write(base64.b64decode(open('b64.txt').read()))"
```

---

### 3. scp -r 目录同步到Windows失败（2025-05会话踩坑）

**现象**: `scp -r /path/{ID}_src/* Administrator@host:"D:\\path\\"` 返回成功但3号Windows上文件不存在。15个存档的_src目录全部同步失败，MD文件同步成功。

**原因**: 
- Windows反斜杠路径与scp通配符不兼容
- `scp -r dir/*` 的glob展开后路径拼接在Windows端出错
- 不报错，静默失败

**解决**: 逐文件scp，或打包成tar后scp单文件：
```bash
# 方法1：逐文件（推荐）
ssh Administrator@192.168.0.107 "mkdir D:\SimonApp\core\资产管理\详情\{ID}_src 2>nul"
for f in /home/simon/asset-manager/资产管理/详情/{ID}_src/*; do
  scp "$f" "Administrator@192.168.0.107:D:/SimonApp/core/资产管理/详情/{ID}_src/"
done

# 方法2：打包后单文件
tar czf {ID}_src.tar.gz {ID}_src/
scp {ID}_src.tar.gz Administrator@192.168.0.107:"D:/SimonApp/core/资产管理/详情/"
```

**验证同步结果**：
```bash
ssh Administrator@192.168.0.107 "dir /b D:\SimonApp\core\资产管理\详情\{ID}_src"
```

---

### 4. MCP Bridge超时导致win_fetch/win_exec不可用

**现象**: 连续多次调用mcp_win_tools_win_exec返回TimeoutError。

**原因**: 3号MCP Bridge进程卡住（可能因长时间空闲或内存问题）。

**解决**: 
1. 先检查MCP Bridge健康：`mcp_win_tools_win_health`
2. 如果超时，改用SSH+cmd：`ssh Administrator@192.168.0.107 "dir /b ..."`
3. SSH走的是cmd不是PowerShell，注意命令语法差异
4. win_fetch仍可用时优先用win_fetch拉取文件（比base64方式可靠）

---

### 5. 归档后必须去重扫描条目（2025-05踩坑）

**现象**: 项目归档为"项目存档"后，扫描结果中仍存在同名/同路径的原始条目（如A0219 Ai_zhishiku与A0305抖店知识库重复）。

**原因**: 扫描和归档是两个独立流程，归档不会自动删除扫描条目。

**解决**: 归档完成后必须执行去重：
```python
import requests
base = 'http://127.0.0.1:8090/api/assets'
all_assets = requests.get(f'{base}?per_page=500').json()['assets']
archives = [a for a in all_assets if a['category'] == '项目存档']
scan_items = [a for a in all_assets if a.get('source') == 'scan' and a['category'] != '项目存档' and a['category'] != '硬件']

# 关键词匹配 → 标记重复 → DELETE
for item in scan_items:
    for archive in archives:
        # 名称或路径重叠即为重复
        if archive_keyword in item['name'].lower() or archive_keyword in item.get('path','').lower():
            requests.delete(f"{base}/{item['id']}")
```

**原则**: 项目存档是完整归档，扫描条目只是发现记录。归档后扫描条目应删除，避免信息冗余。

---

### 6. 分类名称：项目存档 ≠ 知识存档

**背景**: 主人明确指出，这些归档都是做过的电子资产项目，应该叫"项目存档"而不是"知识存档"。

**影响范围**: 
- API注册时 `category` 字段必须为 `"项目存档"`
- 后端 app.py 合并逻辑中 `category == "项目存档"`
- 前端 index.html 侧栏/卡片/详情面板
- Skill模板中的示例

**注意**: 如果改了分类名，必须同步改后端+前端+Skill，否则数据查不到。

---

## 源码包完整度检查

每次归档后验证：

```bash
# 动态获取所有项目存档ID
for id in $(curl -s 'http://127.0.0.1:8090/api/assets?category=项目存档&per_page=100' | python3 -c "import sys,json; [print(a['id']) for a in json.load(sys.stdin)['assets']]"); do
    src="/home/simon/asset-manager/资产管理/详情/${id}_src"
    md="/home/simon/asset-manager/资产管理/详情/${id}.md"
    if [ -d "$src" ]; then
        echo "✓ $id: 源码包 $(ls $src | wc -l) 个文件"
    else
        echo "✗ $id: 缺源码包!"
    fi
    echo "  MD: $(wc -l < $md) 行"
done
```

**不合格判断**:
- 多文件项目（>2个源）无`_src/`目录
- MD内联代码<50行
- 配置文件未存源码包

---

## 项目存档重建验证测试

完成归档后按以下方法验证"删了能否重建"：

1. 找一个项目存档（如A0290）
2. 只看`详情/A0290.md`和`详情/A0290_src/`
3. 尝试按文档在空白机器重建
4. 发现步骤缺失 → 立即补充

**验证维度**:
- [ ] 所有源文件都在`_src/`里？
- [ ] 配置步骤含具体路径和命令？
- [ ] 踩坑记录无遗漏？
- [ ] 重建清单可操作（不是"从备份恢复"）？

---

## 批量归档效率技巧

当需要连续归档多个项目时：

1. **先mkdir所有_src目录**：一次性创建，避免win_fetch报"No such file"
2. **批量win_fetch**：一次调用5-7个文件（并行拉取）
3. **execute_code写MD+注册API**：一个代码块完成MD写入和API注册
4. **最后统一同步3号**：逐文件scp，不要用scp -r dir/*
5. **MCP Bridge不稳定时**：改用SSH cmd命令，win_fetch仍可用时优先用win_fetch
6. **归档后必须去重**：删除扫描结果中与项目存档重复的条目（Step 6）
