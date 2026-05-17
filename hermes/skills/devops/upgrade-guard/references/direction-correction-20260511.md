# 升级守卫方向纠偏记录 (2026-05-11)

## 两个对话的成果对比

| 产出 | 旧对话(211234) | 我的对话 | 最终处理 |
|------|---------------|---------|---------|
| collector.py v1.3 | 写的 | 用了 | 保留，体检工具没问题 |
| upgrade_auditor.py v1.0 | 写的 | 用了 | **重写核心逻辑** |
| baseline.sha256 | 维护的 | 也维护了 | 保留，基线机制本身没问题 |
| upgrade-guard-daily.sh | 没有 | 写的 | 保留，每日采集没问题 |
| upgrade-guard plugin | 没有 | 写的 | **重写拦截逻辑** |
| cron定时采集 | 没有 | 注册了 | 保留 |

## 方向偏差详解

### 旧对话(211234)的错误方向："检测漂移→改回来"
- upgrade_auditor.py的12条风险规则全是检测破坏：FILE_DRIFT、DEP_MISSING、PORT_CONFLICT...
- 结论输出是OK/STOP/WARN
- DeepSeek审查问的是"是否有安全隐患"

### 我的对话的错误方向："检测破坏→拦截阻止"
- plugin的拦截逻辑：高风险→阻止，中风险→警告
- 虽然比旧对话多了plugin和daily，但核心思路还是"防御"

### 正确方向："评估融合→建议方案"
- 用户原话："新沙发进来，评估放哪最合适"
- 核心逻辑：REPLACE/COEXIST/ADJUST/REJECT + 具体融合方案
- Plugin不阻止操作，只记录建议
- DeepSeek审查问的是"如何最优融入体系"

## 具体代码改动

### upgrade_auditor.py改动清单

1. **generate_risk_matrix** — 每个finding增加fusion_strategy字段
2. **12条规则** — 每条增加fusion_plan描述（不只是"有问题"）
3. **matrix返回值** — 增加overall_strategy字段
4. **DeepSeek审查prompt** — 从"安全审查"改为"融合评估"
5. **output_conclusion** — 从OK/STOP/WARN改为REPLACE/COEXIST/ADJUST/REJECT
6. **新增assess子命令** — 专门评估新组件融合方案
7. **run_full_audit标题** — "兼容性审计"改为"融合评估"

### plugin改动清单

1. **docstring** — "拦截"改为"评估建议"
2. **高风险处理** — 从block改为日志记录+return None
3. **中风险处理** — 合并到统一处理逻辑
4. **低风险日志** — "允许执行"改为"建议共存"

## 踩坑：execute_code多replace语法错误

用Python str.replace()做多个替换时，替换了高风险block代码后残留了else分支：

```python
# 错误：return None后面还有else
    return None
    # 无额外处理，上面已统一处理
    else:
        logger.info(...)
        return None
```

修复：删除return None之后的残留else分支。

## 验证结果

- collector.py collect ✅
- matrix --latest ✅ (输出overall_strategy)
- assess --skip-deepseek ✅ (输出融合方案)
- assess 带DeepSeek ✅ (BrowserClaw评估→ADJUST，QEMU评估→ADJUST)
- verify ✅ (PASS)
- plugin加载 ✅ (apt upgrade返回None，不阻止)
- daily.sh ✅ (基线采集正常)
- cron ✅ (每日3:00)
