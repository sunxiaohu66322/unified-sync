# 鸿蒙系统修复清单 v2 (DeepSeek审查通过)

> 日期: 2026-05-06
> 审查: DeepSeek两轮对抗审查通过，无🔴高严重性漏洞
> 完整文件: ~/.hermes/fix_manifest_v2.md

## 执行顺序

1. P0-1: 鲁班默认模型修复 (DEFAULT_MODEL + LUBAN_MODEL env var)
2. P0-2: 工作日志验证 (activity.jsonl写入)
3. P0-3: 全链路测试 (write_code→日志→MCP记忆→清理)
4. P2-1: Phoenix主类属性挂载 (@property延迟加载)
5. P1: 路由决策生效 (方案C优先/方案A兜底)
6. P3: 压缩功能集成 (默认关闭+轻量检查+后台线程)
7. P4: 沙箱/工作流标记实验性延期
8. 重启Hermes全量验证

## 关键设计决策（DeepSeek审查确认）

- DEFAULT_MODEL用明确常量而非空字符串
- 路由方案C优先（不改Hermes核心），方案A最小化5行修改+熔断
- Phoenix属性@property延迟加载+try-except，失败返回None
- 压缩默认关闭，后台线程执行，压缩率<20%放弃
- 沙箱/工作流标记experimental延期

## 日志路径

| 系统 | 路径 |
|------|------|
| 鲁班活动 | ~/.hermes/luban/logs/activity.jsonl |
| 鲁班会话 | ~/.hermes/luban/logs/sessions.json |
| Phoenix MCP | ~/.hermes/logs/phoenix_mcp.log |
| Phoenix进化 | ~/.hermes/phoenix/data/evolution.json |
| Hermes插件 | ~/.hermes/logs/agent.log (grep phoenix_full) |
