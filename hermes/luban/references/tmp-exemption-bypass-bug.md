# /tmp/ 豁免前缀导致守卫被绕过 — 根因分析

**日期**：2026-05-12  
**会话**：20260512_002911_af4188  
**严重性**：HIGH  
**状态**：已修复 ✅

## 现象

执行6项守卫测试时，测试3（AI Agent调用patch写.py文件）未能被拦截。

```python
# 测试：子Agent执行patch写.py
patch(tool="patch", path="/tmp/luban_test/guard_test.py", old_string="...", new_string="...")
# 期望：返回 {"action": "block", "message": "⛔ 鲁班路由拦截"}
# 实际：操作成功，文件被修改
```

## 根因

`plugins/course-correct/__init__.py` 第57-60行：

```python
_LUBAN_EXEMPT_PREFIXES = {
    "/etc/", "/proc/", "/sys/",
    "/tmp/",        # ← 问题在这里
    "/var/tmp/",    # ← 问题在这里
}
```

`/tmp/`和`/var/tmp/`被当作"临时文件目录"豁免，但：

1. **代码文件不在临时目录中**：虽然`/etc/`、`/proc/`、`/sys/`是系统路径不应拦截，但`.py`文件在`/tmp/`下依然是代码文件
2. **测试在临时目录进行**：6项测试套件全部在`/tmp/luban_test/`下执行，所以即使守卫函数本身正常（测试4直接调用验证通过），拦截依然失效

## 诊断链路

```
测试3 FAIL → 检查守卫metrics → hook被触发 → 检查守卫函数本身 → 直接调用返回正确block → 检查豁免前缀列表 → 发现/tmp/在列表中
```

**关键发现**：守卫函数`_on_pre_tool_call`和`get_pre_tool_call_block_message`本身工作正常，直接调用返回正确block消息。问题出在拦截逻辑的上游判断——`_is_code_file_operation`在路径检查阶段就返回了`False`（因为路径在豁免列表中）。

## 修复

**文件**：`plugins/course-correct/__init__.py` 第57-60行

**修复前**：
```python
_LUBAN_EXEMPT_PREFIXES = {
    "/etc/", "/proc/", "/sys/",
    "/tmp/",        # BUG
    "/var/tmp/",    # BUG
}
```

**修复后**：
```python
_LUBAN_EXEMPT_PREFIXES = {
    "/etc/", "/proc/", "/sys/",
    # NOTE: /tmp/ and /var/tmp/ are NOT exempt — code files in temp dirs
    # still need to go through luban (T8 root cause fix 2026-05-12)
}
```

## 验证

修复后6项测试全部通过：
- ✅ 测试1：luban_write_code简单任务
- ✅ 测试2：luban_write_code中等任务
- ✅ 测试3：守卫拦截patch写.py文件（修复后）
- ✅ 测试4：execute_code AST检测拦截.py写入
- ✅ 测试5：luban_read_code读取验证
- ✅ 测试6：白名单外workdir拒绝

## 教训

1. **豁免前缀必须谨慎**：`/tmp/`看似安全（临时文件），但实际上代码文件经常在临时目录中（测试、构建、下载等）
2. **守卫测试必须在代表性路径**：测试套件在`/tmp/`下执行，才能暴露这个bug——如果只在`/home/simon/projects/`下测试，永远发现不了
3. **三层验证缺一不可**：
   - 直接调用守卫函数验证逻辑正确
   - 通过metrics验证hook被触发
   - 在代表性路径上端到端验证拦截生效

## 相关文件

- `plugins/course-correct/__init__.py` — 守卫核心代码，第57-60行
- `hermes_cli/plugins.py` — invoke_hook自动discovery修复（1160-1175行）
