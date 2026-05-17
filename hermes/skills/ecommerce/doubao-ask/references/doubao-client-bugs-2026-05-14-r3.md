# doubao_client.py Bug修复 2026-05-14 第三轮

## Bug7: send_and_wait阶段2死循环

### 现象
```
[18:13:40] [INFO] [等待] 新回复出现(消息框12/10, md5/4, 文本9/9)
[18:13:42] [INFO] [等待] 消息框12个, markdown-body5个, 最后文本长度=9, 稳定=0/3
[18:13:44] [INFO] [等待] 消息框12个, markdown-body5个, 最后文本长度=9, 稳定=0/3
...（无限循环）
```

### 根因分析
1. 阶段2进入条件 `text_len != before_last_md_len` 在新回复恰好与旧回复长度相同时永远为False
2. 场景：旧回复"中国的首都是北京。"（9字符），新回复也是9字符
3. `text_len(9) == before_last_md_len(9)` → 条件不满足 → 阶段2永远不进入
4. `stable_count` 始终为0（因为阶段2的stable_count递增逻辑被跳过），死循环

### 修复
1. **去掉 `before_last_md_len` 和 `text_len != before_last_md_len` 门控**
   - 删除 `before_last_md_len` 变量
   - 阶段1确认新回复出现后，直接进入阶段2

2. **阶段2改用 `md_count > before_md_count` 确认新AI回复**
   - 不再用文本长度对比，用md_count增加来确认有新的AI回复
   - 如果md_count还没增加，等待新markdown-body出现

3. **增加阶段1超时：30秒**
   - 发送后30秒内无新回复则判定发送失败，返回None

4. **增加死循环防护**
   - 连续5次extract_reply返回空则放弃

5. **extract_reply增加调试日志**
   - 预览文本前30字符
   - bodies数量
   - class名

### 测试结果
- 简单问题"中国的首都是哪里？"：9字符回复，8秒完成 ✓
- 长回复"北京三个著名景点"：149字符回复，17秒完成 ✓
- JSON模式"1+1等于几？"：9字符回复，10秒完成 ✓

## Bug8: 空prompt导致无限等待

### 现象
JSON模式传入空prompt，textarea.type("")不触发发送，阶段1永远等不到新回复。

### 修复
send_and_wait开头检查prompt是否为空，空则直接返回None并记录错误日志。

## 修改文件
- `/home/simon/doubao/doubao_client.py`
  - 删除 `before_last_md_len` 变量及相关逻辑
  - 阶段2进入条件改为 `md_count > before_md_count`
  - 增加阶段1超时（30秒）
  - 增加死循环防护（连续5次extract_reply返回空）
  - extract_reply增加调试日志
  - send_and_wait开头增加空prompt检查
