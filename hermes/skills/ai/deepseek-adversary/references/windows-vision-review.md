# DeepSeek 对抗审查参考：Hermes 跨节点图片读取方案

**审查时间**：2026-05-07
**方案**：Windows HTTP图片服务 + mcp_minimax_understand_image 直连
**迭代轮次**：4轮（v1→v2→v3→v4 → ✅通过）
**方案类型**：跨节点安全文件服务

---

## 方案概述

在Windows 3号节点部署轻量Flask HTTP图片服务（端口8091），通过HTTP URL让Linux端的 `mcp_minimax_understand_image` 直接访问Windows文件，替代原来复杂的MCP bridge + SCP + Base64手动链路。

## 核心架构

```
用户: "分析G:\截图.png"
    ↓
mcp_minimax_understand_image(image_source="http://192.168.0.107:8091/img/G:/.../xxx.png")
    ↓
✅ 1步完成
```

降级链：HTTP URL → SCP拉取 → 报错

---

## 每轮发现漏洞

### v1（设计审查）
发现2个🔴：
1. **PowerShell命令注入**：远程路径直接拼入cmd命令，`&`可执行任意命令
2. **Flask debug模式**：debug=True可执行任意代码

### v2（实现审查）
发现2个🔴：
1. **SCP -T缺失**：无`-T`选项时scp可能启用交互式shell，存在命令注入
2. **SCP路径注入**：路径未验证，`-oProxyCommand`等可注入

### v3（实现审查）
发现2个🔴：
1. **白名单前缀绕过**：`startswith("Pictures")` 匹配 `Pictures2`
2. **Skill调用命令注入**：LLM生成的代码可能拼接shell命令

### v4（最终验证）
✅ **审查通过**，无🔴漏洞

---

## 关键修复措施

| 漏洞 | 修复方案 |
|------|---------|
| PowerShell注入 | 改用PowerShell -LiteralPath + Base64编码参数传递 |
| SCP -T缺失 | 所有scp命令添加`-T`选项 |
| SCP `--`分隔符 | `scp -T -i key -- host:path local_path` |
| 白名单前缀绕过 | 追加`os.sep`分隔符 + 精确根目录匹配 |
| Skill调用注入 | 强制subprocess列表形式，禁止shell字符串拼接 |
| UUID临时文件 | 随机UUID，权限0o700 |

---

## 低危提醒（非阻塞）

- **符号链接读取**：白名单目录内存在指向外部文件的symlink/junction可导致越界读取。需确保白名单目录不可被非授权写入。
- **Token暴露**：URL参数传递token可能被日志记录，建议用Header传递。

---

## 特殊规律总结

**安全类方案通常需要4轮**：本方案为典型的安全类实现方案，涉及文件系统操作、多协议（HTTP/SSH/SCP）、路径验证、安全编码等多重技术点。设计审查（v1）检查思路，实现审查（v2-v3）检查代码细节，最终验证（v4）确认所有漏洞已修复。

---

## 部署验证清单

```powershell
# 1. 检查服务状态
sc query HermesImageServer

# 2. 测试health端点
curl http://127.0.0.1:8091/health

# 3. 测试HTTP可达性（从Linux端）
curl -s -o /tmp/test.png -w "%{http_code}" http://192.168.0.107:8091/img/G:/Users/Administrator/Pictures/test.png

# 4. 端到端测试
mcp_minimax_understand_image(image_source="http://192.168.0.107:8091/img/G:/Users/Administrator/Pictures/test.png", prompt="描述图片内容")
```
