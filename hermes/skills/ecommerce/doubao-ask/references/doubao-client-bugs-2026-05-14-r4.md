# doubao_client.py Bug修复 2026-05-14 第四轮

## Bug9: DOM虚拟化导致md_count回落，阶段2死循环

### 现象
```
[20:08:09] 发送后延迟500ms: 消息框6个, markdown-body3个
[20:08:10] 消息框8个, markdown-body3个, 最后文本长度=37
[20:08:11] 等待新markdown-body出现(md=4, before=3) ← 检测到变化
[20:08:13] 等待新markdown-body出现(md=3, before=3) ← 回落!
[20:08:13] 消息框10个, markdown-body3个, 最后文本长度=730
```

### 根因分析
1. 豆包DOM虚拟化：当对话变长时，旧消息的markdown-body元素被移除（虚拟滚动）
2. 阶段2条件 `md_count > before_md_count` 在DOM虚拟化后失效
3. md_count从4回落到3（旧消息被虚拟化移除），条件永远不满足
4. 实际上新回复已经在页面上（文本长度730），只是md_count计数不准

### 关键发现
- `.message-item .markdown-body` 选择器仍然有效
- gparent_ch（按钮容器）不可靠：短回复时按钮容器不出现（gparent_ch一直是1）
- textarea禁用状态不可用：textarea始终 `disabled=False, readOnly=False`
- DOM虚拟化规律：对话越长，越容易触发旧消息元素移除

### 修复方案

#### 1. 阶段2改用 `new_reply_found` 标志（不再依赖md_count）
```python
# 阶段1：检测新回复出现
while not new_reply_found:
    msg_count = get_msg_count()
    md_count = get_md_count()
    if msg_count > before_msg_count or md_count > before_md_count:
        new_reply_found = True
        before_text_len = get_last_text_len()

# 阶段2：检测文本内容稳定（不再要求md_count > before_md_count）
while stable_count < 3:
    text_len = get_last_text_len()
    if text_len > 0:
        if text_len == last_text_len:
            stable_count += 1
        else:
            stable_count = 0
        last_text_len = text_len
    elif not text_appeared:
        # 文本还没出现
        pass
    else:
        # 文本消失（DOM重新渲染），重置计数
        stable_count = 0
```

#### 2. 发送前等待页面渲染完成
```python
# send_and_wait开头，等待SPA渲染完成
self.page.wait_for_selector('[class*="markdown-body"]', timeout=10000)
```
修复了 `before_msg_count=0, before_md_count=0` 的问题（SPA还没渲染完就开始计数）。

#### 3. JSON模式去掉多余导航
`check_login()` 已经导航到聊天页，JSON模式中不再重复 `navigate_to` + `time.sleep(3)`。

### 测试结果
- 短回复"1+1等于几？只回答数字"：1字符回复"2"，10秒完成 ✓
- 中等回复"请用三句话介绍北京"：128字符，15秒完成 ✓
- 长回复"介绍四大发明"：661字符，20秒完成 ✓
- JSON模式端到端：status=success，正确提取回复 ✓
- JSON模式带URL：正确识别URL无法解析 ✓

### 修改文件
- `/home/simon/doubao/doubao_client.py`
  - 阶段2改用 `new_reply_found` 标志，不再依赖 `md_count > before_md_count`
  - 阶段2增加三个分支：文本存在/文本未出现/文本消失
  - send_and_wait开头增加 `wait_for_selector` 等待SPA渲染
  - JSON模式去掉多余的 `navigate_to` + `time.sleep(3)`
