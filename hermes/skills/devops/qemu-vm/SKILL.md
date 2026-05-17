---
name: qemu-vm
version: 0.1.0
description: 在1号Linux上创建和管理QEMU/KVM虚拟机——UEFI引导、TPM 2.0、VirtIO驱动、VNC远程访问、Windows/Linux客户机安装
triggers:
  - QEMU
  - KVM
  - 虚拟机
  - VM
  - qemu-system
  - OVMF
  - swtpm
  - VirtIO
  - VNC
---

# QEMU/KVM 虚拟机管理

在1号Linux节点(i5-4590, 16GB RAM, /mnt/hdd机械硬盘)上创建和管理KVM虚拟机的标准流程。

## 前置条件

```bash
# 验证KVM支持
ls -la /dev/kvm          # 必须存在
lsmod | grep kvm_intel   # 模块已加载
groups simon | grep kvm  # simon在kvm组

# 必装软件
sudo apt install qemu-system-x86 ovmf swtpm
```

## 核心架构（UEFI + TPM 2.0）

Win11和现代Linux都需要UEFI引导。关键配置：

### OVMF固件（UEFI）

**必须用分离的CODE和VARS文件**，不要用合并的OVMF.fd：

```bash
# 正确 ✅
OVMF_CODE="/usr/share/OVMF/OVMF_CODE_4M.fd"    # 只读，共享
OVMF_VARS="$VM_DIR/ovmf_vars.fd"                  # 每个VM独立副本

# 从模板复制VARS
cp /usr/share/OVMF/OVMF_VARS_4M.fd $VM_DIR/ovmf_vars.fd

# QEMU参数
-drive if=pflash,format=raw,readonly=on,file=$OVMF_CODE
-drive if=pflash,format=raw,file=$OVMF_VARS
```

```bash
# 错误 ❌ — 用OVMF.fd同时做CODE和VARS会导致UEFI Shell卡住
-drive if=pflash,format=raw,readonly=on,file=/usr/share/ovmf/OVMF.fd
-drive if=pflash,format=raw,file=ovmf_vars.fd  # 从OVMF.fd复制的
```

### TPM 2.0（Win11必需）

```bash
# swtpm必须在QEMU之前启动
mkdir -p /tmp/vm-tpm  # ⚠️ 必须在/tmp，不能在/mnt/hdd！
swtpm socket \
  --tpmstate dir=/tmp/vm-tpm \
  --ctrl type=unixio,path=/tmp/vm-tpm/swtpm.sock \
  --tpm2 --log level=20

# QEMU参数（QEMU 8.2.2语法）
-chardev socket,id=chrtpm,path=/tmp/vm-tpm/swtpm.sock
-tpmdev emulator,id=tpm0,chardev=chrtpm
-device tpm-tis,tpmdev=tpm0
```

### CDROM挂载（UEFI模式）

UEFI不识别`-boot order=dc`。必须用显式IDE设备：

```bash
# 正确 ✅ — 显式IDE CDROM设备
-device ide-cd,bus=ide.0,drive=cdrom0
-drive id=cdrom0,file=win11.iso,media=cdrom,if=none
-device ide-cd,bus=ide.1,drive=cdrom1
-drive id=cdrom1,file=virtio-win.iso,media=cdrom,if=none

# 错误 ❌ — UEFI无法从这种CDROM引导
-drive file=win11.iso,media=cdrom,index=0
```

### 磁盘（VirtIO）

```bash
# aio=native必须配合cache.direct=on
-drive file=disk.qcow2,if=virtio,format=qcow2,cache.direct=on,aio=native

# 错误 ❌
-drive file=disk.qcow2,if=virtio,format=qcow2,cache=writeback,aio=native
# 报错: aio=native requires cache.direct=on
```

## 完整启动脚本模板

见 `templates/start-vm.sh`。

### 6. Win10 LTSC OOBE键盘导航（高频）

Win10 LTSC 2021安装时OOBE界面的键盘导航：

**复选框勾选**：用Shift+Tab从当前位置逐次导航，不能用鼠标点击（VNC鼠标在QEMU中无效）
```bash
# 场景：OOBE安装选项页面，"我接受许可条款"复选框
# 焦点在复选框时，发送Space(57)勾选
sudo virsh send-key dyserver 57  # Space
```

**"我没有 Internet 连接"**：在网络设置页面左下角，Shift+Tab导航到此选项，Enter跳过Microsoft账户绑定
```bash
# Shift+Tab从"立即连接"往回走到"我没有 Internet 连接"
for i in $(seq 1 8); do
  sudo virsh send-key dyserver 16 2>/dev/null; sleep 0.05
  sudo virsh send-key dyserver 15 2>/dev/null; sleep 0.3
done
sudo virsh send-key dyserver 28  # Enter
```

**"继续执行有限设置"**：在Microsoft账户绑定页面左下角，Shift+Tab导航，Enter跳过账户绑定
```bash
# 从"立即连接"(右下角) Shift+Tab 3次到"继续执行有限设置"(左下角)
```

**常见Tab顺序**（"让我们先从区域设置开始" OOBE页面）：
- Tab 1-5：滚动列表
- Tab 6+："是"按钮（右下角）
- 直接按Enter默认选"中国"，跳到下一步

**OOBE进度自查**：每步截图确认焦点位置，不要连续发多个按键而不验证。

### 7. libvirt NAT网络瘫痪（iptables链缺失）

**症状**：`sudo virsh net-start default` 报错 "error: Failed to start network default"，且日志显示 LIBVIRT_* 链不存在。

**根因**：服务器SSH断开重连后，iptables规则部分丢失（nftables和legacy混用问题），libvirt所需的链被垃圾回收。

**诊断**：
```bash
sudo iptables -L LIBVIRT_INP -n 2>&1 | head -3
# 输出 "Chain LIBVIRT_INP doesn't exist" → 链缺失
```

**修复**：
```bash
# 创建所有LIBVIRT链（必须加 -t nat）
for c in LIBVIRT_INP LIBVIRT_OUT LIBVIRT_FWD LIBVIRT_FWX LIBVIRT_FWO LIBVIRT_FWI LIBVIRT_FWB LIBVIRT_PUB_IN LIBVIRT_PUB_OUT LIBVIRT_PUB_FWD LIBVIRT_PUP_IN LIBVIRT_PUP_OUT LIBVIRT_PUP_FWD; do
  sudo iptables -N $c 2>/dev/null || true
done
sudo iptables -t nat -N LIBVIRT_PRT 2>/dev/null || true
sudo iptables -t nat -N LIBVIRT_PRD 2>/dev/null || true
sudo iptables -t nat -N LIBVIRT_PMAT 2>/dev/null || true
sudo iptables -t nat -N LIBVIRT_NAT 2>/dev/null || true
sudo virsh net-start default
```

**virbr0 UP但不工作**：如果 `ip link show virbr0` 显示 `NO-CARRIER`，说明网桥无物理网卡。用 `virsh attach-interface dyserver bridge virbr0 --current` 切换到桥接网络。

### 8. guestmount只读可写崩溃

**症状**：`sudo guestmount --rw -a disk.qcow2 -i /mnt/point` 崩溃，但 `--ro` 成功。

**绕过**：用 `LIBGUESTFS_BACKEND=direct` 环境变量让guestfish直接用KVM不过appliance：
```bash
export LIBGUESTFS_BACKEND=direct
sudo guestfish --rw -a /mnt/hdd/dyserver-vm/disk.qcow2 << 'EOF'
run
mount /dev/sda1 /
# Windows注册表操作
EOF
```

### 9. Windows ISO "Press any key" 超时导致安装失败 ⚠️ 高频坑

Win10 LTSC和Win11 ISO都会在启动时显示 "Press any key to boot from CD or DVD......"，超时后跳过光盘引导进入UEFI Shell（Win10走BIOS模式）或直接启动硬盘（已有Windows时）。

**诊断**：disk.qcow2只有几百KB，说明Windows安装程序根本没运行。

**修复**：VM启动后5秒内发送任意键：
```bash
sleep 3 && echo "sendkey space" | socat - UNIX-CONNECT:$VM_DIR/monitor.sock
```
写入start-vm.sh的VM启动序列中。只需在首次全新安装时按，安装完成后Windows Boot Manager写入磁盘，不再需要光盘引导。

## 陷阱与踩坑

### 1. KVM权限被拒绝
```
Could not access KVM kernel module: Permission denied
```
**修复**: 用 `sg kvm -c "qemu-system-x86_64 ..."` 包装QEMU命令。即使simon在kvm组，某些shell环境下组权限不生效。

### 2. swtpm socket无法创建在/mnt/hdd
```
Could not open UnixIO socket: Permission denied
```
**原因**: /mnt/hdd是systemd automount的ext4，Unix domain socket创建受限。
**修复**: swtpm的socket和state都放在 `/tmp/vm-tpm/`。

### 3. UEFI Shell出现但不引导CDROM
**症状**: 屏幕显示TianoCore Logo + UEFI Shell，不进入Windows安装。
**原因**: OVMF用了合并的OVMF.fd而非分离的CODE/VARS，或CDROM没用显式IDE设备。
**手动修复**: 在UEFI Shell中输入 `FS0:\\EFI\\Boot\\Bootx64.efi`

### 3b. Windows ISO "Press any key to boot from CD/DVD" 超时 ⚠️ 高频坑
**症状**: VM启动后屏幕顶部一闪而过 "Press any key to boot from CD or DVD......"，然后掉进UEFI Shell。disk.qcow2始终只有几百KB。
**根因**: Windows安装ISO的bootmgr会等待几秒按键确认才从光盘引导。无人值守的headless VM没人按键，超时后跳过光盘引导，掉进UEFI Shell。
**修复**: 启动VM后立即通过QEMU monitor发送按键：
```bash
# 方法1: 启动后5秒内发送任意键（推荐写入start.sh）
sleep 3
echo "sendkey space" | socat - UNIX-CONNECT:$VM_DIR/monitor.sock

# 方法2: 更可靠的脚本——循环检测屏幕+自动按键
# 见 scripts/auto-boot-keypress.sh
```
**注意**: 只需在首次安装时按。安装完成后Windows Boot Manager写入磁盘，不再需要光盘引导。安装完成后应从QEMU参数中移除安装ISO或改boot order。

### 4. Win11安装极慢
**原因**: 机械硬盘读取5GB ISO + 2GB内存不足。
**建议**: 内存至少4GB（Win11安装推荐），安装完成后可降到2GB。

### 5. QEMU monitor命令延迟
通过socat发送monitor命令时，每个字符会被回显，导致输出混乱。这是正常现象，命令仍然执行成功。

## VNC远程访问

```bash
# QEMU VNC端口计算: 5900 + display号
# -display vnc=:2 → 端口5902

# VNC客户端直连（RealVNC/TigerVNC等，RFB协议）
# 地址: 192.168.0.194:5902（注意：不是6080！6080是websockify端口，VNC客户端不能连）

# noVNC Web访问（1号Linux已运行）
http://192.168.0.194:6080/vnc.html?host=192.168.0.194&port=5902

# 截图（通过QEMU monitor）—— 注意：socat回显会导致命令字重复，但命令仍执行成功
echo "screendump /tmp/vm.ppm" | socat - UNIX-CONNECT:$VM_DIR/monitor.sock
sleep 1
# 用PIL转PNG: python3 -c "from PIL import Image; Image.open('/tmp/vm.ppm').save('/tmp/vm.png')"
# 然后用 vision 分析: mcp_minimax_understand_image(image_source='/tmp/vm.png', prompt='...')
```

## 端口转发

```bash
# 将VM内端口映射到宿主机
-netdev user,id=net0,hostfwd=tcp::55421-:44321,hostfwd=tcp::55422-:44322
-device virtio-net-pci,netdev=net0,romfile=
```

## 文件索引

- `templates/start-vm.sh` — 完整启动脚本模板（UEFI+TPM+VirtIO+VNC）
- `references/uefi-boot-debugging.md` — UEFI引导调试记录（6个踩坑+修复）
- `references/dyserver-deployment.md` — DyServer客服系统移植记录（Wine方案+QEMU VM方案）
- `scripts/auto-boot-keypress.sh` — 自动发送按键解决Windows ISO光盘引导超时

## 常用操作

```bash
# 停止VM
echo "quit" | socat - UNIX-CONNECT:$VM_DIR/monitor.sock

# 查看VM状态
pgrep -a qemu-system

# 扩容磁盘
qemu-img resize disk.qcow2 40G

# 发送按键（UEFI Shell操作）
echo "sendkey f" | socat - UNIX-CONNECT:$VM_DIR/monitor.sock
echo "sendkey shift-semicolon" | socat - UNIX-CONNECT:$VM_DIR/monitor.sock  # 冒号
echo "sendkey backslash" | socat - UNIX-CONNECT:$VM_DIR/monitor.sock
echo "sendkey ret" | socat - UNIX-CONNECT:$VM_DIR/monitor.sock
```
