#!/usr/bin/env python3
"""
博主知识扫描器 — 每周定时扫描S+A级博主的新博文
详细文档见同目录 SKILL.md
"""
# 完整脚本在 /home/simon/.hermes/blog-scanner/scan.py
# 此文件为skill引用入口
import subprocess
import sys
result = subprocess.run(
    [sys.executable, "/home/simon/.hermes/blog-scanner/scan.py"],
    capture_output=True, text=True
)
print(result.stdout)
sys.exit(result.returncode)