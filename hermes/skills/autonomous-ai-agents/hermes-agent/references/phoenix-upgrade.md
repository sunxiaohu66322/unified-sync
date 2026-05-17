# Phoenix (不死鸟) 升级指南

## 当前版本
- V5.1.1 (2026-05-04), 基于Hermes v0.12.0
- 安装位置: `~/.hermes/phoenix/`
- 版本文件: `~/.hermes/phoenix/VERSION.md`

## 升级方式

Phoenix是付费产品，**没有内置自动升级命令**。升级方式：

1. 从卖家获取新版zip包（如`phoenix-v5.22-release.zip`）
2. 解压覆盖到`~/.hermes/phoenix/`
3. 运行融合适配: `python3 ~/.hermes/phoenix/auto_fusion.py --apply`
4. 同步phoenix_full plugin到hermes-agent:
   ```bash
   cp ~/.hermes/phoenix/plugins/phoenix_full/__init__.py ~/.hermes/hermes-agent/plugins/phoenix_full/
   ```
5. 重启gateway: `hermes gateway restart`

## 注意事项

- `phoenix-update-check`脚本只检查Hermes版本和融合状态，**不会自动升级Phoenix**
- Phoenix版本与Hermes版本有绑定关系（V5.1.1基于v0.12.0），升级Hermes后需确认Phoenix兼容
- phoenix_full plugin使用`*args/**kwargs`传递，签名兼容性较好
- 升级前备份: `cp -r ~/.hermes/phoenix ~/.hermes/phoenix.bak`

## 相关文件
- `~/.hermes/phoenix/post_upgrade_hook.sh` — Hermes升级后自动融合钩子
- `~/.hermes/phoenix/auto_fusion.py` — 融合适配脚本
- `~/.hermes/phoenix/VERSION.md` — 版本信息
