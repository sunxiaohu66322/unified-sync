---
name: hermes-upgrade-20260503
description: 鸿蒙系统升级：移除Phoenix、双模型架构、CC Switch最高权限
type: project
originSessionId: dd4cc7af-9291-4c51-aea6-52e9d5463949
---
# 鸿蒙系统升级 (2026-05-03)

## 变更概要
从 Hermes 3号模型 + Phoenix 附加系统 → 纯净鸿蒙双模型架构

## 具体变更

### 1. 移除 Phoenix (凤凰) 子系统
- `~/.hermes/config.yaml` plugins.enabled 移除 `phoenix-full`
- `~/.hermes/phoenix/config.json` 设置 `enabled: false`, `router.enabled: false`
- Phoenix 目录保留于 `~/.hermes/phoenix/`，将来可恢复
- Phoenix 桥接端口 8651 不再启动

### 2. 双模型架构
- **运行模型 (model.default)**: `MiniMax-M2.7-highspeed` (provider: `mm`)
- **推理模型 (model.reasoning)**: `MiniMax-M2.7-highspeed` (provider: `MiniMax China`)
- 推理模型用于复杂任务（规划、审核、深度分析），独立于运行模型可单独切换

### 3. CC Switch 最高模型管理权限
- 修改 `D:\Hermes-Agent\hermes_cli\runtime_provider.py` 的 `_get_model_config()` 函数
- 新增 `HERMES_MODEL_OVERRIDE` 环境变量支持，格式: `provider_name:model_name`
- CC Switch 切换模型时设置此环境变量，Hermes 全系统（运行+推理）都走 CC Switch 指定的模型
- 优先级: CC Switch 环境变量 > config.yaml > HERMES_INFERENCE_PROVIDER > auto

### 4. 提供商清理
保留: mm (MiniMax), MiniMax China, xf (讯飞), Zhipu-GLM5.1, huosan (火山引擎)
移除: Qianfan, MiniMax-TokenPlan (冗余)

### 5. 备份
- 原 config.yaml 备份于 `~/.hermes/config.yaml.bak.20260503`

## CC Switch 使用方式
- CC Switch 切讯飞: 设置 `HERMES_MODEL_OVERRIDE=xf:astron-code-latest`
- CC Switch 切 MiniMax: 设置 `HERMES_MODEL_OVERRIDE=mm:MiniMax-M2.7-highspeed`
- CC Switch 切智谱: 设置 `HERMES_MODEL_OVERRIDE=Zhipu-GLM5.1:glm-5.1`
- 清除环境变量则恢复 config.yaml 默认配置

## 回答用户的关键问题
**CC Switch 切讯飞时，Hermes 所有模型都用讯飞吗？**
是的。当 `HERMES_MODEL_OVERRIDE` 设置后，`_get_model_config()` 返回的 provider 和 model 都被覆盖，
Hermes Agent 的所有 LLM 调用（运行模型+推理模型）都会走 CC Switch 指定的提供商和模型。