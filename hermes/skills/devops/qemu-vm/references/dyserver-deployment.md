# DyServer.exe 部署记录

## 项目概述
抖店客服自动回复系统（DyServer.exe），Windows .NET程序（依赖CefSharp浏览器内核），需移植到1号Linux长期运行（24小时不占用Windows资源）。

## 方案A: Wine + 真实X桌面（已失败）

### 根因
CefSharp是Chromium嵌入式浏览器内核（CEF），其hWnd窗口句柄嵌入机制在Wine下不兼容。DyServer.exe顶部菜单正常显示，但主内容区黑屏。

**结论**: Wine不能运行CefSharp程序，换方案。

## 方案B: QEMU/KVM Win10 LTSC VM（当前成功方案）

### 环境
- VM目录: /mnt/hdd/dyserver-vm/
- Windows ISO: win10-ltsc.iso (4.7GB, Windows 10 Enterprise LTSC 2021 x64)
- 磁盘: disk.qcow2 (40GB)
- XML定义: /tmp/vm-win10-final.xml (BIOS模式)
- VNC: display :2 → 端口5902

### 安装步骤（已验证，2026-05-11）

1. 创建VM: sudo virsh define /tmp/vm-win10-final.xml && sudo virsh start dyserver
2. 键盘操作完成OOBE（VNC鼠标点击在QEMU中无效，必须用virsh send-key）
   - 语言+键盘 → Enter
   - "你准备好了吗" → 多次Enter
   - 许可条款 → Shift+Tab到复选框 → Space → Enter
   - "选择安装类型" → Alt+C
   - 选择磁盘 → Enter
   - OOBE区域 → Tab到"是" → Enter
   - OOBE键盘 → Tab到"跳过" → Enter
   - 网络设置 → "我没有 Internet 连接"（Shift+Tab导航，左下角）
   - "继续执行有限设置"（左下角）→ Shift+Tab导航 → Enter
   - 创建本地用户账户

### Autounattend.xml 无人值守安装（备选）

用xorriso添加Autounattend.xml到ISO可跳过整个OOBE：
xorriso -outdev /mnt/hdd/dyserver-vm/win10-ltsc-oobe.iso -clone /mnt/hdd/dyserver-vm/win10-ltsc.iso -map /tmp/Autounattend.xml /Autounattend.xml -boot_image any replay

### 已知坑

1. VNC鼠标点击无效: 必须用键盘（virsh send-key）
2. "Press any key to boot from CD"超时: VM启动后5秒内发送任意键
3. Win10 LTSC不需要TPM: BIOS模式即可，比Win11简单
4. 网络SLIRP模式DNS不完整: 切换到桥接virbr0网络

## 资源占用对比

| 方案 | 内存 | CPU | 稳定性 | 难度 |
|------|------|-----|--------|------|
| Wine + 真实桌面 | ~800MB | 低 | 差 | 低 |
| QEMU Win10 LTSC | ~2GB | 中 | 高 | 中 |
| QEMU Win11 + TPM | ~2GB | 中高 | 高 | 高 |

## 端口占用

- 44321-44323: DyServer.exe（被pmcd占用，QEMU用55421-55423转发）
- 5902: QEMU VNC（display :2）
- 6080: noVNC Web界面（可选）
