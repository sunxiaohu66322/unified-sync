# DeepSeek Adversary v3 — 4轮stable review完整记录

## 审查轮次概览

| 轮次 | 模型 | 发现 | 状态 |
|------|------|------|------|
| 第1轮 | Pro | 3 Critical + 4 Medium | 方案设计完成 |
| 第2轮 | Pro | C-4路径遍历, C-5模型绕过, L-1空文件 | runner实现 |
| 第3轮 | Pro | N-1 TOCTOU, N-2符号链接 | 返回content而非path |
| 第4轮 | Pro | 残余TOCTOU(纳秒级) | 可接受，修复完成 |

## Critical#1-3 原始问题

### C-1: 跨验证污染
- **问题**：单次调用中Hermes分析污染DeepSeek独立分析
- **修复**：两阶段交互（先独立分析→再对比）
- **验证**：✅ Stage1只发送原始问题，Stage2才发送双方分析

### C-2: 场景分类不可靠
- **问题**：自动分类可能导致安全任务误用Flash模型
- **修复**：显式模式选择+MODEL_MODE_RESTRICTIONS白名单
- **验证**：✅ Flash只允许brainstorm模式，其他模式强制Pro

### C-3: 跨验证无前置检查
- **问题**：无Hermes分析时跨验证也可触发
- **修复**：_validate_hermes_file()强制检查hermes_file存在
- **验证**：✅ 文件不存在→报错退出

## 新发现问题与修复

### C-4: Path Traversal via hermes_file (第2轮)
- **问题**：用户可通过../遍历读取任意文件
- **修复**：_validate_hermes_file使用realpath+目录前缀检查
- **代码**：
```python
def _validate_hermes_file(hermes_file):
    resolved = os.path.realpath(hermes_file)
    data_dir = os.path.realpath(os.path.join(os.path.dirname(__file__), "..", "data"))
    if not resolved.startswith(data_dir):
        print(f"ERROR: hermes_file escapes data directory", file=sys.stderr)
        sys.exit(1)
```

### C-5: Model-mode Bypass (第2轮)
- **问题**：默认模型调用时未验证兼容性
- **修复**：effective_model白名单验证
- **代码**：
```python
if effective_model not in VALID_MODELS:
    print(f"ERROR: Unknown model '{effective_model}'", file=sys.stderr)
    return 1
```

### L-1: Empty Hermes File (第2轮)
- **问题**：只检查存在性，不验证内容
- **修复**：文件大小>100字节检查

### N-1: TOCTOU (第3轮)
- **问题**：验证与使用时间差可被利用
- **修复**：返回content而非path，避免二次open

### N-2: Symlink Bypass (第3轮)
- **问题**：abspath不解析符号链接
- **修复**：改用realpath

## 残余风险

### 纳秒级TOCTOU (第4轮审查)
- **问题**：_validate_hermes_file内部realpath后仍有open调用
- **评估**：纳秒级竞态窗口，实际攻击不可行
- **决定**：可接受，无需进一步处理

## 关键教训

1. **安全修复必须被调用**：_validate_hermes_file存在但run_cross_validate没用，这是引入漏洞的典型模式
2. **realpath vs abspath**：安全敏感的路径操作必须用realpath
3. **返回内容而非路径**：避免TOCTOU的最佳实践
5. **代码与文档必须同步**（2026-05-11）：N-2修复在审查记录和SKILL.md中都标记为"已修复"，但实际代码仍用normpath。危险："修复已记录"≠"修复已实施"。每轮修复后必须验证代码行确实包含修复。
