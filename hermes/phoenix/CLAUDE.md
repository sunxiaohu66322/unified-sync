# Phoenix V4.8 — 不死鸟智能架构

## 项目位置
~/.hermes/phoenix/

## 版本
V4.8（2026-05-01）

## 当前状态
- 111个Python文件，11个板块全部存在
- Hermes原生能力融合度100%（58/58功能）
- 安装包：~/Desktop/phoenix-v48-release.zip
- 跨平台：macOS / Linux / Windows

## 11个板块
1. **Core** — 配置/状态/任务管理
2. **Router** — 双维度智能路由（关键词+LLM理解）
3. **Executor** — 任务分解/预审批/微压缩/深度压缩
4. **Memory** — 三层记忆系统（短期+事实+长期）
5. **Self-heal** — 抗体库/错误处理/进化引擎/故障剧本
6. **Integration** — Gateway API/路由钩子
7. **Security** — 审批系统/权限管理/Token追踪
8. **Adapt** — Hermes自动适配
9. **Sandbox** — Docker沙箱执行
10. **Workflow** — 持久化工作流
11. **GitHub** — GitHub集成

## 安装方式
解压 phoenix-v47-release.zip → bash install.sh → 配置Key(Nous Portal) → restart

## 测试状态
- 单元测试：24/24 通过
- 链路测试：7/7 通过
- 审计评分：8.5/10（Claude Opus 4.7）

## 约束
- 主要改动phoenix.py，其他文件尽量不改
- 保持向后兼容，已有测试不能挂
- 不要删除任何已有功能

## 外部增强（不侵入源码）

### safe_json_writer — JSON原子写入修复
- 位置：`~/.hermes/phoenix/extern/safe_json_writer.py`
- 作用：修复JSON并发写入导致文件损坏的问题（经DeepSeek v4-pro 4轮对抗审查，零漏洞）
- 原理：monkey-patch `Path.write_text` 和 `builtins.open`，仅对 `~/.hermes/phoenix/data/` 目录下的文件使用原子写入（临时文件+os.replace+fcntl.flock）
- 安装：在 phoenix_full 插件加载 Phoenix 后自动调用 `install_patches()`
- 影响：Phoenix主进程、MCP Server进程、phoenix_full插件的所有写入操作均受保护
- 测试：5线程×10次并发写入验证通过，文件完整性100%

### 修改记录
| 日期 | 文件 | 修改内容 | 原因 |
|------|------|----------|------|
| 2026-05-07 | extern/safe_json_writer.py | 新增：SafeJsonWriter + Path.write_text/builtins.open monkey-patch | 修复JSON并发写入导致文件损坏 |
| 2026-05-07 | plugins/phoenix_full/__init__.py | 添加：install_patches() 调用 | 安装原子写入补丁 |
| 2026-05-07 | phoenix_mcp_server.py | 修改：`_write_json` 从 `open("w")+json.dump` 改为 `path.write_text()` | 与补丁集成 |

