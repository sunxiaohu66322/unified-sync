#!/bin/bash
# Memory Steward cron wrapper — 自动预检+stdout输出+日志双写
# 修改原因：20+次cron agent违反铁律（跳过预检、用旧版无stdout脚本）
# 2026-05-09: 将预检和stdout输出嵌入脚本本身，无论agent如何调用都能正确运行
cd ~/.hermes/memory-steward

# 自动部署并运行预检
mkdir -p scripts/
cp -f ~/.hermes/skills/phoenix/memory-steward/scripts/pre-scan-checks.sh scripts/ 2>/dev/null
chmod +x scripts/pre-scan-checks.sh 2>/dev/null
if [ -f scripts/pre-scan-checks.sh ]; then
    bash scripts/pre-scan-checks.sh
fi

# 扫描（stdout + 日志双输出，不再重定向到日志导致stdout为空）
python3 memory_steward.py "$1" 2>&1 | tee -a ~/.hermes/memory-steward/logs/cron.log
