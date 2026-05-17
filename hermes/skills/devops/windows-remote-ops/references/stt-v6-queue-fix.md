# STT v6 队列卡死 + 刷新丢失 Bug 修复记录

**日期**: 2026-05-09
**模板版本**: v6 (22,240 bytes, 569 lines)
**部署位置**: F:\stt-20250805\templates\index.html

## Bug 1: 队列识别完一个不继续下一个

### 根因

`getProgress()` 函数在 `/progressbar` 返回错误（`res.code !== 0`）时，直接 `return` 退出，没有调用 `done` 回调。

调用链：
```
processQueue() → doProcess() → /process API → getProgress() → /progressbar 轮询
                                                                    ↓ 出错
                                                              return (不调done)
                                                                    ↓
                                                        Promise 永远不 resolve
                                                                    ↓
                                                    processQueue() 递归中断
                                                                    ↓
                                                        后续任务全部卡死
```

### 修复

1. `getProgress()` 加 `resolved` 标志防止重复 resolve，**所有退出路径**都调用 `done`：
   - `res.code !== 0` → `done({error: true})`
   - `res.data >= 1` → `done({result})`
   - `.catch()` → 重试（不立即失败，网络抖动不应中断队列）

2. `doProcess()` 的 `.catch()` 也确保 resolve：
   ```javascript
   .catch(function(e) {
     resolve({error: '网络错误', file_name: file.data});
   });
   ```

3. `processQueue()` 的 `.then()` 里无论成功失败都继续调 `processQueue()`

### 铁律

**JS Promise 链式队列中，任何一环的 Promise 不 resolve 就会卡死整条链。** 每个环节必须在所有分支（成功/失败/异常）都 resolve，否则用 `finally` 兜底。

## Bug 2: 刷新页面丢失未完成任务

### 根因

前端状态变量（`task_queue`、`pending_files`、`is_queue_running`）都是 JS 内存变量，刷新即丢失。后端 `tasks_history.json` 有记录，`/tasks` API 也能返回，但前端只在任务历史面板显示，没有恢复进度条和轮询。

### 修复

新增 `restoreActiveTasks()` 函数，页面加载时：
1. 调 `/tasks` API 获取所有未完成任务（processing/queued/pending）
2. 在 preview 区域恢复文件项和状态显示
3. 对 processing 状态的任务重新启动 `/progressbar` 轮询
4. 用 `polling_keys` 字典防止重复轮询

```javascript
// 页面加载时
loadTasks();           // 恢复任务历史面板
restoreActiveTasks();  // 恢复未完成任务的进度显示和轮询
```

### 注意

- `polling_keys` 字典是必须的：`loadTasks()` 的3秒定时刷新可能和 `restoreActiveTasks()` 同时触发轮询
- queued/pending 状态的任务不需要前端轮询——后端 `shibie()` 线程会自动从 `cfg.TASK_QUEUE` 取任务执行，前端只需在任务历史面板显示状态即可
- 只有 processing 状态需要前端轮询 `/progressbar`

## 后端架构补充

后端 `shibie()` 是单线程串行处理 `cfg.TASK_QUEUE`：
- 一次只处理一个任务
- 处理完后从队列取下一个
- 队列空时 sleep(2) 轮询

前端 `processQueue()` 也是串行的——第一个 `doProcess` resolve 后才处理第二个。这意味着：
- 前端串行调 `/process`，后端串行处理
- 如果前端卡住（Bug 1），后端队列里只有一个任务，处理完就空了
- 排队中的任务在前端 `task_queue` 里，不在后端 `cfg.TASK_QUEUE` 里
- 刷新后前端 `task_queue` 丢失，但后端 `cfg.TASK_QUEUE` 可能还有 pending 任务（服务启动时恢复的）
