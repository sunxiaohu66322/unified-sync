---
name: upgrade-guard
description: 升级融合评估系统 — 新组件/升级引入前的兼容性评估与融合方案建议。不是"检测破坏→阻止"，而是"评估融合→建议方案"。每日基线采集+实时评估+DeepSeek对抗审查。
version: 2.0
---

# 升级融合评估系统 (Upgrade Guard v2.0)

> **核心理念**：新沙发搬进来之前，先评估放哪最合理——新比旧好就替换，不如旧就不换。拥抱改变，但让改变融入体系。

## 触发条件

- 用户要引入新组件（新MCP server、新skill、新服务、新工具）
- 用户要升级现有组件（pip upgrade、apt upgrade、npm update）
- 用户问"能不能装XXX"、"XXX和现有的YYY兼容吗"
- Hermes自己检测到升级类命令（plugin自动触发）

## 系统架构

```
~/.hermes/audit/
├── collector.py              ← 8维度系统指纹采集（每日+按需）
├── upgrade_auditor.py        ← 核心评估引擎（matrix/assess/verify/audit）
├── upgrade-guard-daily.sh    ← 每日基线采集脚本
├── baseline.sha256           ← 关键文件基线
├── daily/                    ← 每日基线快照（保留7天）
├── logs/                     ← 审计日志
└── audit_*.json              ← 评估报告

~/.hermes/hermes-agent/plugins/upgrade-guard/
└── __init__.py               ← Plugin hook（pre_tool_call评估建议）
```

## 四种融合策略

| 策略 | 含义 | 行动 |
|------|------|------|
| **REPLACE** | 新组件比旧的好，建议替换 | 替换旧组件，更新配置 |
| **COEXIST** | 新组件与现有体系兼容，可以共存 | 直接安装，无需调整 |
| **ADJUST** | 新组件需要调整配置才能融入 | 先调配置，再安装 |
| **REJECT** | 新组件不适合当前体系 | 不引入，或找替代方案 |

## 使用方式

### 1. 评估新组件（最常用）
```bash
python3 ~/.hermes/audit/upgrade_auditor.py assess \
  --component "BrowserClaw MCP" \
  --description "新增BrowserClaw浏览器操控MCP server，替代Playwright MCP，提供Snapshot+Ref定位能力"
```

### 2. 快速检查当前体系状态
```bash
python3 ~/.hermes/audit/upgrade_auditor.py matrix --latest
```

### 3. 验证系统完整性
```bash
python3 ~/.hermes/audit/upgrade_auditor.py verify
```

### 4. 手动采集基线
```bash
python3 ~/.hermes/audit/collector.py collect
```

### 5. 跳过DeepSeek快速评估
```bash
python3 ~/.hermes/audit/upgrade_auditor.py assess \
  --component "新工具" --description "描述" --skip-deepseek
```

## 自动触发

- **每日3:00**：cron自动采集基线（`upgrade-guard-daily.sh`）
- **升级命令**：plugin检测到apt/pip/npm upgrade类命令时自动评估（不阻止，只记录建议）

## 评估流程

```
新组件描述
    ↓
[Step 1] collector采集当前系统指纹（8维度）
    ↓
[Step 2] 风险矩阵自动判定（12条规则 → fusion_strategy）
    ↓
[Step 3] DeepSeek对抗审查（融合建议，不是安全审查）
    ↓
[Step 4] 输出结论（REPLACE/COEXIST/ADJUST/REJECT + 具体方案）
```

## 风险矩阵规则（12条）

| 规则 | 检测内容 | 默认融合策略 |
|------|----------|-------------|
| FILE_DRIFT | 基线文件漂移 | ADJUST（更新基线反映演进） |
| VERSION_GAP | 版本差距过大 | ADJUST（需调整兼容配置） |
| DEP_MISSING | 依赖缺失 | ADJUST（先装依赖再融入） |
| PORT_CONFLICT | 端口冲突 | ADJUST（调整端口分配） |
| MCP_DOWN | MCP服务不可用 | ADJUST（修复后融入） |
| SVC_INACTIVE | 关键服务未运行 | ADJUST（启动后融入） |
| SKILL_MISSING | 缺少必要skill | COEXIST（安装skill即可） |
| CONFIG_NEEDED | 需要配置变更 | ADJUST（调整配置后融入） |
| WINDOWS_NEEDED | 需要Windows节点 | COEXIST（跨节点共存） |
| LUBAN_NEEDED | 需要鲁班写代码 | COEXIST（走鲁班即可） |
| HERMES_UPGRADE | 需要升级Hermes | ADJUST（先升级再融入） |
| RESOURCE_LIMIT | 资源不足 | REJECT（资源不够不引入） |

## DeepSeek审查Prompt要点

审查问的不是"是否有安全隐患"，而是：
1. 新组件与现有体系的兼容性
2. 新组件是否比旧组件更好（功能/性能/维护性）
3. 融入方案的具体步骤
4. 潜在的连锁影响

## ⚠️ 关键设计决策

### 为什么不阻止升级？

用户明确表示：系统要拥抱改变，不是保守防御。评估的目的是"怎么安排最合理"，不是"能不能做"。Plugin只记录建议，不阻止操作。

### 为什么保留基线机制？

基线漂移不是"坏事"，而是"体系演进的正常现象"。FILE_DRIFT的融合策略是ADJUST（更新基线），不是REJECT（拒绝改变）。

## ⚠️ 踩坑记录

### 1. execute_code绕过鲁班修改.py文件

当鲁班MCP超时（>120s）时，可以用`execute_code`的Python `str.replace()`直接修改.py文件。但要注意：
- 多个replace可能互相影响，产生语法错误
- 修改后必须`py_compile.compile()`验证语法
- 修改后必须`importlib.util.spec_from_file_location()`验证加载

### 2. Plugin的str.replace()残留代码

替换代码块时，如果旧代码有if/elif/else结构，只替换了部分分支，会留下dangling else。解决：替换后检查缩进层级和return语句后的代码。

### 3. 两个对话方向偏差合并

旧对话做的是"检测漂移→改回来"（防御），新对话做的是"检测破坏→拦截阻止"（保守）。两者都不对——用户要的是"评估融合→建议方案"（拥抱改变）。合并时保留共用的基础设施（collector、baseline、daily），重写核心逻辑（auditor、plugin）。

## 与其他系统的关系

| 系统 | 关系 |
|------|------|
| sysarchive | 快照+回滚（升级后的安全网） |
| system-health-check | 全面自检（包含升级守卫状态） |
| course-correct | 跑偏检测（不同维度） |
| luban | 代码修改走鲁班（upgrade-guard不写代码） |
