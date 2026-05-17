#!/bin/bash
# QEMU自动按键脚本 — 解决Windows ISO "Press any key to boot from CD/DVD" 超时问题
# 用法: 在启动QEMU后立即运行此脚本
# 参数: $1 = monitor.sock路径, $2 = 等待秒数(默认3)

MONITOR_SOCK="${1:-/mnt/hdd/dyserver-vm/monitor.sock}"
WAIT_SEC="${2:-3}"

echo "等待${WAIT_SEC}秒后发送按键触发光盘引导..."
sleep "$WAIT_SEC"

# 发送空格键触发 "Press any key to boot from CD/DVD"
echo "sendkey space" | socat - UNIX-CONNECT:"$MONITOR_SOCK" 2>/dev/null
echo "已发送空格键"

# 等待一下再发一次，确保捕获
sleep 2
echo "sendkey space" | socat - UNIX-CONNECT:"$MONITOR_SOCK" 2>/dev/null
echo "已发送第二次空格键（保险）"

# 30秒后截图确认是否进入安装界面
sleep 30
echo "screendump /tmp/vm-boot-check.ppm" | socat - UNIX-CONNECT:"$MONITOR_SOCK" 2>/dev/null
sleep 1
if [ -f /tmp/vm-boot-check.ppm ]; then
    python3 -c "
from PIL import Image
import sys
img = Image.open('/tmp/vm-boot-check.ppm')
# 检测是否有大面积蓝色（Windows安装界面特征）
pixels = list(img.getdata())
blue_count = sum(1 for p in pixels if p[2] > 200 and p[0] < 100 and p[1] < 100)
ratio = blue_count / len(pixels)
if ratio > 0.1:
    print('✅ 检测到Windows安装界面（蓝色占比{:.1%}）'.format(ratio))
else:
    print('⚠️ 未检测到Windows安装界面（蓝色占比{:.1%}），可能需要手动检查'.format(ratio))
img.save('/tmp/vm-boot-check.png')
" 2>/dev/null || echo "无法分析截图，请手动检查VNC"
fi
