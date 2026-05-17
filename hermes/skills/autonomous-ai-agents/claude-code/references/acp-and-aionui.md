# ACP Protocol & AionUi Research (2026-05-13)

## ACP (Agent Client Protocol)

- **Official spec**: https://agentclientprotocol.com
- **SDK**: `@agentclientprotocol/sdk` (npm, latest v0.21.0)
- **GitHub**: https://github.com/agentclientprotocol/typescript-sdk
- **Origin**: Created by Zed editor team (like LSP for coding agents)
- **Transport**: JSON-RPC over stdio (local) or HTTP/WebSocket (remote, WIP)
- **Reuses MCP types** where possible, adds custom types for agentic UX (diffs, permissions)

### How ACP Works

- **Local agents** run as sub-processes, communicating via JSON-RPC over stdio
- **Remote agents** can be hosted in cloud, communicating over HTTP or WebSocket (still WIP)
- Protocol includes: session management, permission requests, config/model snapshots, context usage tracking
- Claude Code supports ACP via `claude --acp --stdio` flag

### Hermes Already Uses ACP

Hermes's `delegate_task` with `acp_command: 'claude'` and `acp_args: ['--acp', '--stdio']` is the **same ACP protocol**. No new integration needed.

## AionUi Evaluation

- **Repo**: https://github.com/iOfficeAI/AionUi
- **Stars**: 24,884 | **Forks**: 2,259 | **License**: Apache-2.0
- **Tech**: Electron + Vite + React + Bun + TypeScript
- **Created**: 2025-08-07 | **Active**: Yes (pushed yesterday)
- **Open Issues**: 506

### What AionUi IS

A **multi-AI Agent desktop GUI client** — not an agent framework or orchestration layer. Core value:
1. Built-in agent engine (no CLI needed, works out of box)
2. ACP protocol to manage 20+ CLI agents (Claude Code, Codex, Hermes, etc.)
3. Team Mode (Leader+Teammate multi-agent collaboration)
4. WebUI remote access + Telegram/飞书/钉钉/微信 integration
5. Cron scheduled tasks (24/7 unattended)
6. Office document generation (PPT/Word/Excel via OfficeCLI)

### What AionUi is NOT

- Not an API-level orchestration framework
- Not a headless agent coordinator
- Not a replacement for Hermes's Telegram→Agent pipeline

### Why AionUi Doesn't Solve Hermes→Claude Code

| Dimension | Hermes Current | AionUi |
|-----------|---------------|--------|
| Control | `delegate_task` + ACP stdio | GUI manual operation |
| Automation | Cronjob fully automatic | Cron (but needs GUI running) |
| Headless | ✅ Pure CLI | ⚠️ Needs Electron, WebUI mode can be headless |
| Context | Hermes manages | AionUi manages (SQLite) |
| MCP sharing | Per-agent config | ✅ Unified MCP management |

**Core issue**: AionUi solves "give multiple CLI agents a unified GUI" — our problem is "programmatically orchestrate agents from Telegram". Different layers.

### AionUi Potentially Useful For

1. **3号Windows visual Agent management** — monitor Claude Code via WebUI from phone
2. **Team Mode multi-agent collaboration** — Leader assigns to multiple Teammates with shared workspace + async mailbox

### Why NOT to Adopt

1. Architecture conflict — adds Electron GUI layer between Hermes and agents
2. Protocol redundancy — ACP already natively supported by Hermes
3. Heavy dependency — Electron + Bun + SQLite on Linux server
4. 506 open issues — quality uncertain
5. 外挂铁律 conflict — modifying Electron app harder than Hermes config

## Actual Improvement Directions for Hermes→Claude Code

1. **Optimize ACP SDK usage** — use `@agentclientprotocol/sdk` Node.js library directly instead of `claude --acp --stdio` subprocess
2. **Enhance `delegate_task` context passing** — let Claude Code receive richer project context
3. **Implement agent shared workspace** — borrow AionUi Team Mode's async mailbox model
