# AionUi 项目研究结论 2026-05-13

## 项目概况
- GitHub: https://github.com/iOfficeAI/AionUi
- Stars: 24,884 ⭐ | Forks: 2,259 | License: Apache-2.0
- 创建: 2025-08-07 | 最近更新: 2026-05-12 | Open Issues: 506
- 技术栈: TypeScript, Electron, Vite, React, Bun, SQLite

## 核心发现

### ACP协议层
- 依赖: `@agentclientprotocol/sdk: ^0.18.2` + `@modelcontextprotocol/sdk: ^1.20.0`
- ACP实现在 `src/process/acp/` 目录下
- 包含: `AcpRuntime.ts`, `IdleReclaimer.ts`, session管理, compat层
- **和我们用的 `claude --acp --stdio` 是同一个协议**

### 架构定位
AionUi 是**多AI Agent桌面客户端**（Electron GUI），不是程序化编排器。它的价值是：
- 可视化管理多个CLI Agent（20+种）
- Team Mode（多Agent异步协作）
- 统一的ACP协议层

### 对Hermes+Claude Code问题的结论

**AionUi 不能解决 Hermes 控制 Claude Code 的难题**，原因：

1. **架构冲突** — AionUi是Electron桌面应用，需要GUI环境。Hermes是Telegram→Agent链路，无头运行。两者运行模式不兼容。
2. **协议重复** — AionUi的ACP层和Hermes已用的`--acp --stdio`是同一个协议，没有增量价值。
3. **依赖过重** — 引入AionUi需要Electron+Bun+SQLite+React，对服务器环境是过度依赖。
4. **不能提高SDK成功率** — 用的同一个`@agentclientprotocol/sdk`，SDK兼容性问题依然存在。
5. **不能解决守卫误判** — AionUi不碰Hermes的plugin层，守卫逻辑不受影响。

### AionUi的真正价值场景
- 3号Windows可视化监控Agent执行状态
- 多Agent异步协作的Team Mode
- 非技术人员通过GUI管理AI Agent

## 未来改进方向
真正能改善Hermes→Claude Code链路的不是换GUI客户端，而是：
1. 直接使用 `@agentclientprotocol/sdk` 的 Node.js 库（而不是通过 `claude --acp --stdio` 子进程）
2. 增强 delegate_task 的上下文传递
3. 守卫智能化（v7方案）
