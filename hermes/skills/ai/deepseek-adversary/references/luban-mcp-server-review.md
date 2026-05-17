# 鲁班MCP Server安全审查 — 7轮迭代完整记录

**日期**：2026-05-09
**方案**：鲁班MCP Server（方案B）
**最终结果**：v7 审查通过

## 迭代过程

### R1: 方案B(MCP Server)胜出
- 发现1个🔴：course-correct可能拦截MCP工具
- 修复：验证拦截列表只有terminal/write_file/patch，MCP工具不受影响

### R2: 代理+截断问题
- 发现2个🔴：HTTP代理干扰（subprocess继承http_proxy导致502）+ MCP不支持流式工具响应（长输出截断）
- 修复：清空代理变量+结果写入临时文件返回摘要

### R3: read_code路径漏洞
- 发现1个🔴：luban_read_code无路径限制，可读取任意文件
- 修复：增加路径白名单校验（workdir+results目录）

### R4: write_code绕过安全模型
- 发现1个🔴：luban_write_code无路径限制，等于绕过course-correct的安全边界
- 修复：增加workdir白名单校验+Claude Code CLI的--disallowedTools双重防护

### R5: 白名单过宽
- 发现1个🔴：workdir白名单允许整个/home/simon/，可写.bashrc等dotfiles
- 修复：限制到预定义项目目录列表（从配置文件读取）

### R6: 两个新漏洞
- 发现2个🔴：
  1. 通配符模式导致os.path.realpath崩溃（路径含*不存在→FileNotFoundError）
  2. allowed_workdirs.json自身在白名单内可被覆写（自引用白名单权限提升）
- 修复：_pattern_real()分离目录和通配符+移除~/.hermes/*从白名单

### R7: 通过
- 0个🔴漏洞
- DeepSeek确认所有修复solid，审查通过

## 关键方法论收获

### 1. 安全类方案的"漏洞链"现象
每轮修复一个漏洞，经常暴露出下一个漏洞。这不是审查不力，而是安全设计的固有复杂性：
- 修复"无路径限制"→暴露"路径限制过宽"
- 修复"路径限制过宽"→暴露"白名单包含配置自身"
- 修复"白名单范围"→暴露"通配符与realpath冲突"

### 2. 自引用白名单是经典漏洞
工具能修改自己的安全配置 = 安全边界形同虚设。必须确保配置文件不在工具的可写范围内。

### 3. 通配符与realpath不兼容
`os.path.realpath("/home/simon/projects/*")` 会崩溃，因为路径不存在。必须先分离目录部分（realpath）再拼接通配符部分。

### 4. 代理变量必须清理所有大小写变体
Linux环境中http_proxy和HTTP_PROXY是不同的变量，requests/curl等库可能读取大写版本。必须同时清理：http_proxy, https_proxy, HTTP_PROXY, HTTPS_PROXY, all_proxy, ALL_PROXY。

### 5. execute_code沙箱的中文docstring陷阱
在execute_code工具中写入含中文docstring的Python代码会触发SyntaxError。解决方案：避免在execute_code中使用三引号中文docstring，改用注释或纯英文。

## 审查文件位置
- /tmp/ds_luban_prompt_v1.txt ~ v7.txt（7个prompt）
- /tmp/ds_luban_review_v1.txt ~ v7.txt（7个审查结果）
- /tmp/luban-investigation-report.md（调查报告）
