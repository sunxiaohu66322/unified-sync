---
name: QuickSwitch 封存记录
description: QuickSwitch/InspirationClip 项目完整封存记录——AHK语音灵感收集工具，4个脚本+3个Python依赖+快捷键清单
type: project
originSessionId: d5885e6b-b9a3-497d-bfa8-86d49e12496c
---
# QuickSwitch 项目封存记录

**封存日期**: 2026-05-06

## 项目概述
QuickSwitch 是一个 AutoHotkey v1.1 工具集，核心功能是语音灵感收集→Xmind思维导图的快速流水线。最初是窗口切换工具，后演变为灵感收集系统。

## 封存资产清单

### AHK 脚本（4个，全部在 `G:\Users\Administrator\Documents\Disabled-QuickSwitch\`）

| 文件 | 大小 | 日期 | 说明 |
|------|------|------|------|
| QuickSwitch.ahk | 2.5KB | 2025-03-07 | 原始版：MButton切换阶跃AI窗口 |
| QuickSwitch_Full.ahk | 11.8KB | 2025-03-15 | 完整版：窗口切换+灵感收集+自动流转 |
| QuickSwitch_Simple.ahk | 13.4KB | 2025-03-16 | 极简版：提示词编辑+整理发送+30秒自动关闭 |
| QuickSwitch_Test.ahk | 2.1KB | 2025-03-15 | 测试版：最小化验证版 |

### Python 依赖脚本（3个，在 `D:\SimonApp\Scripts\`，未封存——可能被其他流程使用）

| 文件 | 大小 | 日期 | 说明 |
|------|------|------|------|
| clip_to_xmind.py | 4.9KB | 2025-03-15 | 剪贴板内容→Xmind文件 |
| extract_xmind.py | 3.2KB | 2025-03-15 | 提取Xmind收集箱内容 |
| clear_xmind.py | 2.4KB | 2025-03-15 | 清空Xmind收集箱 |

### 配置文件
- `InspirationClip.ini` — 存储在 `%AppData%`，保存窗口位置和提示词。封存时已不存在。

## 已释放的快捷键

| 快捷键 | 功能 | 使用版本 |
|--------|------|----------|
| `Alt+`` | 语音输入开始/结束切换 | Full/Simple/Test |
| `MButton`（鼠标中键） | 灵感窗口内Transfer / 切换阶跃AI | Full/Simple/原版 |
| `Ctrl+Shift+`` | 紧急重置（关闭灵感窗口） | Full/Simple/Test |
| `Enter`（InspirationClip窗口内） | 立即流转到Xmind | Full/Simple |

## 封存操作记录
1. 终止 PID 13856（QuickSwitch_Full.ahk 进程）
2. 移动 QuickSwitch_Simple.ahk → Disabled-QuickSwitch/
3. 移动 QuickSwitch_Test.ahk → Disabled-QuickSwitch/
4. 验证无残留 AHK 进程
5. 验证无残留配置文件

## 注意事项
- Python 依赖脚本（clip_to_xmind.py 等）未封存，可能被其他流程使用
- 如需恢复，运行任意 .ahk 文件即可，但需确保 Python 路径 `C:\Python314\python.exe` 和脚本路径 `D:\SimonApp\Scripts\` 仍有效
- 语音输入依赖 Ctrl+F2 快捷键触发外部语音识别软件
