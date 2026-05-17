---
name: SimonApp Projects Clarification
description: SimonApp 里各项目的用途区分，避免混淆
type: reference
originSessionId: 99e8fd39-4ce2-4dc9-aafa-1f24df57b9fa
---
## SimonApp 项目用途对照表

| 项目 | 用途 | 备注 |
|------|------|------|
| **CodePilot_New** | Claude Code 的桌面 GUI 前端客户端 | 不是命令快捷方式工具，是 Claude Code 的可视化界面 |
| **custom-manager** | OpenClaw 跨平台管理工具 (Tauri+React) | AI助手配置与服务管理，不是命令快捷方式 |
| **ChatALL / simonAppChatALL** | 多模型并行对话工具 (Vue) | 同时跟GPT/Claude/Gemini聊天 |
| **chatall_frontend** | ChatALL 的纯HTML前端原型 | 三栏并行对话界面，不是微信风格 |
| **Launcher/command_controller.py** | 桌面悬浮命令控制器 (Tkinter) | 简单按钮列表，点击执行命令，但不是微信通讯录风格 |
| **core/python_launcher** | Python项目快速启动器 (CustomTkinter) | 项目卡片式，点击启动Python服务 |
| **OpenClaw-Pilot-小白版开发方案.md** | 设计文档，三栏布局（项目树+聊天+技能面板） | 方案文档，不是已实现的项目 |

**关键区分**：
- CodePilot = Claude Code 的 GUI 前端（类似 Cursor/VS Code 的聊天界面）
- 用户要找的项目 = 微信通讯录风格的命令快捷方式独立软件（每个"联系人"是一条命令+中文说明，点击自动生成/执行命令）

## 已清理（2026-05-04）
- **command_controller.py**: 已移除所有过时命令（打开SimonApp/启动后端/启动Web/刷新桌面/打开记事本/语音转文字/Kiro自动点击/查看点击日志），只保留"启动小说写作器"
- **python_launcher config.json**: 已移除所有过时项目（记忆服务/LangChain引擎/思维导图挂件/自动点击助手/Kiro多账号启动器），只保留"小说写作器"，路径从F盘修正为D盘