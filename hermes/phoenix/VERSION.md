# Phoenix Architecture V5.1.1

## 版本信息
- 版本号：V5.1.1（MIMO智能路由器）
- 发布日期：2026-05-04
- 基于Hermes Agent v0.12.0
- 安装包：~/Desktop/phoenix-v5.1.1-release.zip

## V5.1.1 核心升级

### MIMO智能路由器（成本杀手）
- **问题**：图片描述/问题里包含"深度"两个字 → 误触发深度模式 → 烧$40+
- **根因**：关键词硬匹配，"深度学习"、"这张图很有深度"全部误触发
- **修复**：新增_mimo_intent_analyze()函数，调MIMO v2.5做意图分析，关键词只做兜底
- **成本对比**：误触发 Opus $40 → MIMO分析 $0.001（省40000倍）
- **新增函数**：_mimo_intent_analyze() — 同步HTTP调MIMO，~500 token完成推理

### 路由流程（V5.1.1）
```
用户消息 → 预筛（<0.1s，零成本）
  ├── 无深度关键词 → return None（MIMO直接处理）
  └── 有关键词 → MIMO意图分析（1-3s，$0.001）
        ├── NORMAL → 不触发（"深度学习"→NORMAL）
        └── DEEP → 再用关键词判断具体档位 → 弹确认框
        └── MIMO失败 → 回退关键词兜底
```

### Prompt工程（MIMO推理模型特性）
- MIMO v2.5是reasoning模型，输出在reasoning字段，content可能为None
- 代码同时检查content和reasoning，两者任一有[LEVEL:DEEP]即判定DEEP
- max_tokens=500（推理需要足够token完成思考）
- timeout=15s（推理模型较慢）

### 从V5.1.0升级
```bash
# 备份
cp ~/.hermes/phoenix/plugins/phoenix_full/__init__.py ~/.hermes/phoenix/plugins/phoenix_full/__init__.py.bak

# 解压覆盖
unzip phoenix-v5.1.1-release.zip -d /tmp/phoenix-patch/
cp /tmp/phoenix-patch/plugins/phoenix_full/__init__.py ~/.hermes/phoenix/plugins/phoenix_full/

# 同步到bundled
cp ~/.hermes/phoenix/plugins/phoenix_full/__init__.py ~/.hermes/hermes-agent/plugins/phoenix_full/

# 重启
hermes gateway restart
```

## V5.1.0 基础功能（保留）
- P0修复：模型切换端点问题（switch_model完整切换）
- P0修复：所有非chat任务需确认才切模型
- 确认框真实Token估算
- Hermes原生路由融合
