# STT字幕识别服务 API

## 服务地址

`http://127.0.0.1:9977` — 运行在Windows 3号节点本机

## 端点

| 方法 | 路径 | 用途 |
|------|------|------|
| GET | `/` | 服务主页（返回HTML前端） |
| POST | `/upload` | 上传音视频文件 |
| POST | `/process` | 提交识别任务 + 获取结果 |
| POST | `/progressbar` | 轮询识别进度 |

## 上传文件

```
POST /upload
Content-Type: multipart/form-data
Field名: audio
```

响应：
```json
{"code":0, "msg": "filename.mp4"}
```

## 提交识别任务

```
POST /process
Content-Type: application/x-www-form-urlencoded
```

参数：
| 参数 | 值 | 说明 |
|------|-----|------|
| language | `zh` | 语言 |
| model | `medium` | 模型（另有base等） |
| data_type | `srt` | 输出格式 |
| switch | `on` | 开关 |
| isIndependent | `on` | 独立模式 |
| wav_name | filename.mp4 | 上传时返回的文件名 |

第一次调用：提交任务
第二次调用（进度100%后）：获取识别结果SRT文本

响应（结果）：
```json
{"code":0, "result": "1\n00:00:00,000 --> 00:00:02,000\n字幕文本内容..."}
```

## 轮询进度

```
POST /progressbar
Content-Type: application/x-www-form-urlencoded
```

参数同 `/process`

响应：
```json
{"code":0, "data": 0.95}
```

`data` 值 0.0~1.0，1.0 表示完成。

## 超时设置

- 上传：按文件大小，1MB/秒，最少60秒
- 识别轮询：总超时 = max(600秒, 文件MB × 30秒)
- 轮询间隔：10秒

## 已集成的参数

在下载器中使用的固定参数：
- `language='zh'`
- `model='medium'`
- `data_type='srt'`
- `switch='on'`
- `isIndependent='on'`
