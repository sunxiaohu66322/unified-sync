# STT Upload→Process Flow Debugging (2026-05-09)

## 问题：上传后不自动识别

### 症状
用户上传文件后，前端只显示"上传成功"，不会自动开始识别。需要手动点击"加入队列"按钮。

### 根因
前端v4的`allDone`回调只调了`renderPreview()`显示预览，没有自动调`addToQueue()`开始识别。

### 修复
v5前端：`allDone`回调直接调`startQueue()`，删除"加入队列"按钮，上传即识别。

### 后端API验证（已通过）

完整三步流程测试（Python requests模拟）：

```
Step 1: POST /upload (multipart, field=audio)
  → {code:0, data:"test_audio.wav", msg:"上传成功"}

Step 2: POST /process (form-urlencoded)
  body: wav_name=test_audio.wav&model=medium&language=zh&data_type=srt&switch=on&isIndependent=on
  → {code:0, msg:"ing"}

Step 3: POST /progressbar (form-urlencoded, same body as process)
  → {code:0, data:0.0~1.0, msg:"ok"}
  data>=1 时返回 result 字段
```

### 上传wav文件的bug（未修复）

upload函数逻辑（start.py L171-194）：
```python
noextname, ext = os.path.splitext(audio_file.filename)  # ext='.wav'
wav_file = os.path.join(cfg.TMP_DIR, f'{noextname}.wav')  # test_audio.wav
video_file = os.path.join(cfg.TMP_DIR, f'{noextname}{ext}')  # test_audio.wav ← 同名！
audio_file.save(video_file)
params = ["-i", video_file, "-ar", "16000", "-ac", "1", wav_file]  # ffmpeg -i test_audio.wav ... test_audio.wav
```

当上传.wav文件时，video_file和wav_file路径相同，ffmpeg拒绝输入输出同名，报：
`Error opening output file F:\stt-20250805\static\tmp\test_audio.wav.`

**修复方案**：当ext='.wav'时，如果文件已经是16kHz单声道，直接使用；否则先保存到临时名再转换。

### KeyError: 'lang5' 的真正含义

日志中 `KeyError: 'lang5'` 出现在 start.py /process 路由（L331）：
```python
if not os.path.exists(wav_file):
    return jsonify({"code": 1, "msg": f"{wav_file} {cfg.transobj['lang5']}"})
```

这不是"lang5参数缺失"，而是**wav文件不存在**时，错误处理路径引用了`cfg.transobj['lang5']`（"文件不存在"），但`cfg.transobj`可能未正确初始化（LANG值不在langlist中）导致KeyError。实际场景：上传失败后wav文件不存在，process路由走到这个分支就炸了。

### layui upload done回调格式

layui upload的`done(res, index, upload)`回调中，`res`就是服务器返回的JSON对象：
- `res.code` = 服务器返回的code字段
- `res.data` = 服务器返回的data字段（wav文件名）
- `res.msg` = 服务器返回的msg字段（⚠️是文字如"上传成功"，不是文件名！）

layui会检查`res.code`：code=0触发done，code!=0触发error。

### layui upload choose回调获取原始文件名

`done`回调的`res.msg`是"上传成功"不是文件名。要获取原始文件名，需在`choose`回调用`obj.preview`：

```javascript
var originalNames = {};
upload.render({
  choose: function(obj) {
    obj.preview(function(index, file, result) {
      originalNames[index] = file.name;  // index→原始文件名
    });
  },
  done: function(res, index) {
    if (res.code === 0 && res.data) {
      originalNames[res.data] = originalNames[index];  // wavName→原始文件名
    }
  }
});
```

`choose`回调在选择文件后触发，`obj.preview(function(index, file, result))`可获取每个文件的`file.name`。`done(res, index, upload)`的`index`与`preview`的`index`对应，可用于关联。

### 前端CFG字段与process API的对应

前端JS:
```javascript
var field = Object.assign({}, CFG, {wav_name: file.data});
// field = {language:"zh", model:"medium", data_type:"srt", switch:"on", isIndependent:"on", wav_name:"xxx.wav"}
```

POST /process 使用 `new URLSearchParams(field)` 编码为 `application/x-www-form-urlencoded`。

### 测试命令模板

```bash
# 在3号Windows上用Python测试完整流程
ssh Administrator@192.168.0.107 'python -X utf8 -c "
import requests, time
STT=\"http://127.0.0.1:9977\"
with open(r\"C:\Users\Administrator\test.mp3\", \"rb\") as f:
    r = requests.post(f\"{STT}/upload\", files={\"audio\": (\"test.mp3\", f, \"audio/mpeg\")}, timeout=30)
print(\"Upload:\", r.text)
res = r.json()
if res[\"code\"] == 0:
    form = {\"wav_name\": res[\"data\"], \"model\": \"medium\", \"language\": \"zh\", \"data_type\": \"srt\", \"switch\": \"on\", \"isIndependent\": \"on\"}
    r = requests.post(f\"{STT}/process\", data=form, timeout=30)
    print(\"Process:\", r.text)
    for i in range(60):
        time.sleep(1)
        r = requests.post(f\"{STT}/progressbar\", data=form, timeout=10)
        d = r.json()
        print(f\"{i}s: {d}\")
        if d.get(\"data\",0) >= 1: break
"'
```
