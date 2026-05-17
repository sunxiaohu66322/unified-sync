#!/bin/bash
# Wine应用启动脚本模板
# 关键：DISPLAY=:1（真实X桌面）、stdin重定向</dev/null>（防CefSharp崩溃）
export DISPLAY=:1
export WINEPREFIX=/home/simon/.wine
cd /mnt/hdd/<APPNAME>
export WINEDEBUG=fixme-all,warn-all
exec wine <APP>.exe </dev/null
