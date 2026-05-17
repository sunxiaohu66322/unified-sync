# STT 前端Bug修复记录（v5→v6→v7）

## v5→v6 修复（2026-05-09）

### Bug 1: 队列识别完一个不继续下一个

**症状**：上传多个文件，第一个识别完后队列卡死，后续任务永远不执行。

**根因**：`getProgress()` 在 `/progressbar` 返回错误（`res.code !== 0`）时直接 `return`，不调用 `done` 回调。导致 `doProcess()` 的 Promise 永远不 resolve，`processQueue()` 的递归调用被阻断。

**修复**：
```javascript
// getProgress 中加 resolved 标志，出错时也调 done
var resolved = false;
if (res.code !== 0) {
  resolved = true;
  delete polling_keys[key];
  setStatus(fileName, res.msg || '识别失败', 'error');
  done({res: res, fileName: fileName, error: true});  // 关键：出错也resolve
  return;
}
```

同时 `doProcess` 的 `.catch()` 也确保 resolve（网络错误不卡队列）。

### Bug 2: 刷新页面丢失未完成任务

**症状**：上传5个文件，第1个识别中，刷新页面后前端预览区全空，进度条消失。

**根因**：前端 `task_queue`/`pending_files`/`is_queue_running` 是JS内存变量，刷新即丢。后端 `tasks_history.json` 有记录，`/tasks` API 也能返回，但前端只在任务历史面板显示，没有恢复进度条和轮询。

**修复**：新增 `restoreActiveTasks()` 函数：
1. 页面加载时调 `/tasks` API 获取 processing/queued/pending 任务
2. 在 preview 区域恢复文件项和状态显示
3. 对 processing 状态重新启动 `/progressbar` 轮询
4. 用 `polling_keys` 字典防重复轮询

## v6→v7 修复（2026-05-09）

### Bug 3: 文件名不显示（只显示"上传成功"）

**症状**：上传后预览区只显示"上传成功"，无法区分哪个文件。

**根因**：`renderPreview()` 用 `f.msg` 显示文件名，但后端 `/upload` 返回 `{code:0, msg:"上传成功", data:"xxx.wav"}`，`msg` 是文字不是文件名。

**修复**：用 layui upload 的 `choose` 回调获取原始文件名：
```javascript
choose: function(obj) {
  pending_files = [];
  obj.preview(function(index, file, result) {
    originalNames[index] = file.name;  // 记录 index→原始文件名
  });
},
done: function(res, index) {
  if (res.code === 0 && res.data) {
    originalNames[res.data] = originalNames[index];  // 转为 wavName→原始文件名
  }
  pending_files.push(res);
}
```

显示时 `displayName()` 优先用 `originalNames[wavName]`，fallback 到去掉 `.wav` 后缀。

### Bug 4: 识别完一直弹窗要保存字幕文件

**症状**：每个文件识别完都弹出浏览器下载弹窗，要求保存srt文件。

**根因**：`CFG.switch = 'on'`，识别完成后 `exportText()` 触发浏览器下载。但后端 `shibie()` 函数已经在识别完成后自动保存srt文件到 `static/tmp/` 目录（start.py L289-297），前端不需要再弹窗。

**修复**：`CFG.switch` 从 `'on'` 改为 `'off'`。

## 关键教训

1. **Promise链中任何环节出错不resolve，会导致整个队列卡死**。所有异步路径（成功/失败/异常）都必须resolve。
2. **layui upload的`done(res, index, upload)`中`res.msg`是服务器返回的msg字段**，不是文件名。要获取原始文件名需在`choose`回调用`obj.preview`。
3. **后端已自动保存srt时，前端`switch`必须设`'off'`**，否则弹窗干扰用户。
4. **前端状态恢复**：刷新后需要从后端API恢复未完成任务的状态，不能只依赖JS内存变量。

## 当前版本

- **v7**：`F:\stt-20250805\templates\index.html`（21,792 bytes）
- **备份**：index.html.bak6 = v6版, index.html.bak5 = v4版
- **后端**：start.py 未改动，v5版本的任务持久化+自动保存srt+TMP清理逻辑不变
