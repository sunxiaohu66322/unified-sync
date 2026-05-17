# QEMU UEFI引导调试记录

## 会话: 2026-05-08 DyServer Win11 LTSC VM部署

### 环境
- 宿主: 1号Linux (i5-4590, 16GB, /mnt/hdd机械硬盘)
- 客户: Windows 11 Enterprise LTSC 中文评估版
- QEMU 8.2.2, OVMF, swtpm

### 问题1: aio=native需要cache.direct=on
```
qemu-system-x86_64: aio=native was specified, but it requires cache.direct=on
```
修复: `cache=writeback,aio=native` → `cache.direct=on,aio=native`

### 问题2: KVM权限被拒绝
```
Could not access KVM kernel module: Permission denied
```
simon已在kvm组，但shell环境不继承组。修复: `sg kvm -c "qemu-system-x86_64 ..."`

### 问题3: swtpm socket无法在/mnt/hdd创建
```
Could not open UnixIO socket: Permission denied
```
/mnt/hdd是systemd automount ext4，不支持Unix socket创建。修复: 放到/tmp/vm-tpm/。

### 问题4: tpmdev语法错误
```
Parameter 'type' expects a TPM backend type
Supported TPM types: passthrough, emulator
```
QEMU 8.2.2不支持`-tpmdev socket`。正确语法:
```
-chardev socket,id=chrtpm,path=/tmp/vm-tpm/swtpm.sock
-tpmdev emulator,id=tpm0,chardev=chrtpm
-device tpm-tis,tpmdev=tpm0
```

### 问题5: UEFI Shell出现但不引导CDROM（最关键）
**症状**: 屏幕显示TianoCore Logo + UEFI Shell文字，永远不进入Windows安装。

**根因**: 两个问题叠加——
1. OVMF用了合并的OVMF.fd同时做CODE和VARS pflash（应该用分离的OVMF_CODE_4M.fd + OVMF_VARS_4M.fd）
2. CDROM用`-drive file=xxx,media=cdrom,index=0`挂载，UEFI无法识别为可引导设备

**修复**:
```bash
# 1. 用分离的CODE/VARS
-drive if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd
-drive if=pflash,format=raw,file=$VM_DIR/ovmf_vars.fd  # 从OVMF_VARS_4M.fd复制

# 2. 用显式IDE CDROM设备
-device ide-cd,bus=ide.0,drive=cdrom0
-drive id=cdrom0,file=win11.iso,media=cdrom,if=none
```

**手动引导（应急）**: 在UEFI Shell中输入:
```
FS0:\EFI\Boot\Bootx64.efi
```
QEMU monitor发送按键:
```bash
echo "sendkey shift-semicolon" | socat - UNIX-CONNECT:monitor.sock  # 冒号
echo "sendkey backslash" | socat - UNIX-CONNECT:monitor.sock         # 反斜杠
```

### 问题6: Win11安装极慢
5GB ISO在机械硬盘上，2GB内存，安装程序加载需要10+分钟。建议安装阶段给4GB内存。

### 截图分析技巧
QEMU monitor截图是PPM格式，用PIL转换:
```python
from PIL import Image
img = Image.open('/tmp/vm.ppm')
img.save('/tmp/vm.png')
```
分析屏幕内容:
- 97%黑+3%灰(152,152,152)+黄(255,255,0) = UEFI Shell
- 99%黑+0.2%白 = Windows启动动画（旋转点）
- 大面积蓝色 = Windows安装界面
