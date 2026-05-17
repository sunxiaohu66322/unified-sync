# Guard v3.2 — 已永久移除（2026-05-09）

## 移除决策

Guard plugin已于2026-05-09永久移除，原因：
1. **误报严重**：注释/字符串中的关键词被误判，连 `# SSH也没输出` 都拦截
2. **自锁死**：修改guard自身代码时被自己拦截，形成死锁
3. **可绕过**：无扩展名文件、python -c内存修补、硬链接等都能绕过
4. **ROI为负**：误报打断工作流的代价远大于漏报的后果

替代方案：luban skill软路由 + course-correct plugin行为监控。代码修改仍应通过鲁班skill，但不再硬拦截。

## 历史升级记录（v3.1 → v3.2，仅供参考）

### P0修复（2026-05-08）
- `_has_dangerous_execute_code_patterns()` 函数定义补上
- execute_code分支正确调用该函数

### P1误报修复（2026-05-08 → 05-09）
1. 注释/字符串剥离：`_strip_shell_comments()` 和 `_strip_python_non_code()` 接入
2. python3 -c短命令(≤80字符)放行
3. pip install/wget移除拦截
4. 受保护扩展名缩小为仅 `.py .js .ts .sh .bash .zsh`

### 紧急放行密码
- `_EMERGENCY_PASSWORD = "LUBAN-BREAK"` — 已随guard一起删除

## 踩坑记录（历史教训，仍值得参考）

### 坑1：plugin hook在内存中不会自动卸载
禁用plugin后必须重启Hermes，当前会话的hook仍在内存中生效。

### 坑2：config.yaml和目录必须同步
plugin启用/禁用需要：mv目录 + 改config.yaml + 重启Hermes，三步缺一不可。

### 坑3：鲁班执行复杂任务超时
800+行文件的复杂重构可能超时。鲁班适合明确的代码任务。
