---
name: Everything Config Fix
description: Everything文件搜索工具的关键配置修复记录：USN增量更新、索引优化、内存不足
type: project
originSessionId: 2ebf6b16-5873-4637-853b-d13da39392a7
---
## 根因
Everything 每次开机要10多分钟加载数据库，因为8个NTFS卷的USN增量更新全部关闭（`ntfs_volume_load_recent_changes=0`），导致每次全量扫描。
同时系统页面文件100%满（95.8GB/95.8GB），Everything报 `out of memory, error: 1455`。

## 修复内容

### 1. INI配置（D:\Users\Administrator\AppData\Roaming\Everything\Everything.ini）
- `ntfs_volume_load_recent_changes=1,1,1,1,1,1,1,1`（开启所有卷USN增量更新）
- `index_size=0` / `fast_size_sort=0`（关闭大小索引，减少内存）
- `index_date_modified=0` / `fast_date_modified_sort=0`（关闭修改日期索引）
- `index_date_created=0` / `index_date_accessed=0` / `index_attributes=0`（已关闭，保持）

### 2. 页面文件（需重启生效）
- C盘：保持原有 16350-95816 MB
- F盘：新增 8192-32768 MB（注册表 HKLM\...\Memory Management\PagingFiles）

### 3. Everything服务
- 服务名：Everything，启动类型：Automatic
- 开机自动运行并加载索引，无需用户手动打开

## 注意
- 不要把 Everything.ini 设为只读，会导致 Everything 无法保存任何设置
- 如果USN配置被改回0，重新设为1即可恢复秒级启动
- 关闭的索引项（size/date_modified）搜索仍可用，只是排序稍慢
