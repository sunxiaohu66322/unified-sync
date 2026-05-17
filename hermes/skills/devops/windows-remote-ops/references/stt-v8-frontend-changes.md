# STT v8 前端修复记录（2026-05-09）

## v8 变更内容

### 1. choose回调追加模式修复（解决"刷新后上传记录丢失"的部分根因）

**文件**: `F:\stt-20250805\templates\index.html`

**问题**: 每次选择文件触发`choose`回调时，代码执行`pending_files = []`清空数组，导致分批选择文件时前一批全部丢失。

**修复**:
```javascript
// 旧代码（v7）:
choose: function(obj, uploadFiles) {
  pending_files = [];  // ← 每次都清空！
  // ...
}

// 新代码（v8）:
choose: function(obj, uploadFiles) {
  // 不再清空，改为追加
  var originalName = obj.preview && obj.preview.name || file.name;
  originalNames[file.name] = originalName;
  pending_files.push({wav_name: res.data, file: file});
  updatePendingUI();
}
```

### 2. 字幕保存路径设置UI（解决"文件保存到哪去了"）

**新增元素**:
- 输入框 `#save-dir-input`（上传区域下方）
- startQueue()读取输入值，拼接为`save_dir`字段传给后端
- 任务历史中显示📁图标表示保存路径

**后端支持**: `start.py:318-320`已处理`save_dir`参数，提供则用提供的值，否则用`cfg.TMP_DIR`（`F:\stt-20250805\static\tmp\`）

**实测验证（curl）**:
```
上传: POST /upload → {"code":0,"data":"stt_test_880.wav","msg":"上传成功"}
处理: POST /process (save_dir=F:\stt_test_output) → {"code":0,"msg":"ing"}
轮询: POST /progressbar → {"code":0,"data":1,"msg":"ok","result":""}
```

## 两个仍需浏览器实测验证的问题

### 问题1: 队列不自动继续下一个

**用户描述**: "多个视频直接加入队列，它这边识别完一个，不会进行下一个识别"

**已修复**: choose回调追加模式理论上解决了"文件丢失导致队列中断"的问题

**验证方法**:
1. 打开 `http://192.168.0.107:9977/`
2. Ctrl+F5 强制刷新（清除浏览器缓存）
3. 上传3个视频文件（不要一起选，分两批选）
4. 观察：第一个识别完成后是否自动开始第二个
5. 预期：队列连续处理，不卡死

**可能的其他根因**:
- 如果追加模式修复后仍卡死，可能是`processQueue()`的Promise链在某个环节断了
- 需要在浏览器Console中加`console.log`调试

### 问题2: 刷新页面丢失已上传未识别的文件

**用户描述**: "上传完多个视频以后，只要刷新页面，之前上传的全都白上传了"

**问题本质**: `pending_files`数组是JS内存变量，刷新页面后全部丢失。即使后端`/tasks`API能查到"上传成功"的任务，前端也不知道有哪些文件已上传还在排队。

**修复方案思考**:
- 方案A（前端）: `localStorage.setItem('pending_uploads', JSON.stringify(pending_files))`，刷新后从localStorage恢复
- 方案B（后端）: 新增API `GET /pending_uploads` 返回已上传未开始识别的文件列表
- 方案C（推荐）: 利用现有`/tasks`API，tasks中status='pending'的就是已上传未识别的，前端刷新后从`/tasks`恢复pending状态任务的文件名

**关键**: `/tasks` API返回的任务中，`key`字段对应wav文件名，`status`为'pending'表示已上传未开始识别

**验证方法**:
1. 上传2个文件（不要开始识别）
2. 刷新页面
3. 观察：文件列表是否恢复显示
4. 预期：pending任务的文件名显示在preview区域，可继续识别

## v8 部署验证（本 session 实测）

**当前代码状态**（通过SSH直接检查Windows文件系统确认）：
```
156: var pending_files = [];
281: // [v8 fix] startQueue: 从输入框读取save_dir，传递给后端
286: var field = Object.assign({}, CFG, {wav_name: file.data, save_dir: saveDir});
395: if (t.save_dir) html += '  <span class="task-savedir" title="保存路径:' + t.save_dir + '">📁</span>';
508: // [v8 fix] choose回调：不清空pending_files，支持追加（分批选择文件场景）
513: pending_files.push(res);
523: allDone: function() {
527: startQueue();
```

**/tasks API 确认 save_dir 已持久化**（curl实测）：
```json
{"code":0,"data":[{"key":"...","wav_name":"...","status":"done",
  "save_dir":"G:\\\\江湖下载包\\\\已处理视频","result":"..."}]}
```

**验证命令（Playwright缓存不可信时用）**：
```bash
# 通过SSH直接检查Windows文件系统，绕过浏览器缓存
ssh administrator@192.168.0.107 "powershell -Command \"Get-Content 'F:\stt-20250805\templates\index.html' -Encoding UTF8 | Select-String -Pattern 'save_dir|pending_files|字幕保存路径'\"" 2>&1

# 检查STT服务是否在运行
ssh administrator@192.168.0.107 "netstat -ano | findstr 9977"

# 直接调API验证后端save_dir支持
ssh administrator@192.168.0.107 "powershell -Command \"(Invoke-WebRequest -Uri 'http://127.0.0.1:9977/tasks' -UseBasicParsing).Content\""
```

## 两个核心 Bug 根因（深入分析）

### Bug 1: 队列不自动继续

**表面原因（v8已修）**：choose回调每次清空pending_files，分批上传时第一批被清掉。

**隐藏原因**：前端`allDone`是一次性把所有文件的`/process`都提交了，但后端是串行处理队列（`cfg.TASK_QUEUE.pop(0)`）。如果上传后不等待结果直接刷新：
- 前端不知道后端已经在处理中
- `restoreActiveTasks()`能恢复`processing`状态的任务（从`/tasks`API）
- 但**队列顺序**和**save_dir与每个文件的关联**会丢失（`/tasks`返回的任务列表没有保留队列顺序）

**当前状态**：choose追加模式已修，Bug1表面原因已解决。隐藏原因（队列顺序丢失）仍存在但可能不影响实际使用（除非用户刷新页面时队列中有多个文件在processing/pending）。

### Bug 2: 刷新丢失上传记录

**根因**：没有后端API来持久化"已上传但未开始识别"的文件列表。

- `/upload`成功 → 文件已在`static/tmp/`，但没有任何记录
- `/tasks` API只记录调用过`/process`的任务（status: pending/processing/done）
- `pending_files`是JS内存变量，刷新页面即丢失
- **刷新后**：后端`static/tmp/`有文件，`/tasks`查不到，前端也不知道有这些文件

**修复方案**：
- 方案A（前端localStorage）：`localStorage.setItem('pending_uploads', JSON.stringify(pending_files))`，刷新后恢复
- 方案B（后端新增API）：`POST /pending_upload` 在每次`/upload`成功后记录到`pending_uploads.json`；`GET /pending_uploads` 返回列表；`/process`成功后从pending列表移除
- 方案C（利用现有API）：后端在`/upload`成功后自动提交一个`status=pending`的task记录到`tasks_history.json`，这样`/tasks`就能查到所有文件

**推荐方案C**：改动最小，后端只需在`/upload`成功后将文件名以`status=pending`写入`tasks_history.json`。这样`/tasks`API就能返回"已上传未处理"的文件，前端刷新后`restoreActiveTasks()`能自动恢复。

## v8 部署记录

- 模板大小: 22,017 bytes（526行）
- 备份: `index.html.bak7`（v7版）、`index.html.bak8`（本次）
- 重启服务: `nssm restart STTService`
- 验证: `ssh ... "powershell -Command \"(Get-Content 'F:\stt-20250805\templates\index.html' -Raw).Length\""` → 22017
