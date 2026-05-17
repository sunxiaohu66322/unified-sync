#!/bin/bash
# QEMU/KVM VM 启动脚本模板 — UEFI + TPM 2.0 + VirtIO + VNC
# 使用方法: 复制到VM目录，修改变量后运行
set -e

VM_DIR="/mnt/hdd/vm-name"          # VM目录（改为你自己的）
VNC_PORT=2                          # VNC显示号（端口=5900+此值）
MEMORY=4096                         # 内存MB（Win11安装至少4GB，装完可降到2GB）
CPUS=2                              # CPU核心数
DISK="$VM_DIR/disk.qcow2"           # 主磁盘
ISO_INSTALL="$VM_DIR/install.iso"   # 安装ISO（装完系统后可移除）
ISO_VIRTIO="$VM_DIR/virtio-win.iso" # VirtIO驱动ISO（Windows专用）
OVMF_CODE="/usr/share/OVMF/OVMF_CODE_4M.fd"
OVMF_VARS="$VM_DIR/ovmf_vars.fd"
TPM_DIR="/tmp/vm-tpm"              # TPM必须在/tmp
TPM_SOCK="$TPM_DIR/swtpm.sock"

# === 初始化（仅首次运行）===
# cp /usr/share/OVMF/OVMF_VARS_4M.fd $OVMF_VARS
# qemu-img create -f qcow2 $DISK 40G

# === 启动swtpm ===
mkdir -p "$TPM_DIR"
if ! pgrep -f "swtpm.*$TPM_SOCK" > /dev/null 2>&1; then
  swtpm socket \
    --tpmstate dir="$TPM_DIR" \
    --ctrl type=unixio,path="$TPM_SOCK" \
    --tpm2 --log level=20 &
  sleep 2
fi

# === 启动QEMU ===
exec sg kvm -c "qemu-system-x86_64 \
  -name 'VM' \
  -machine pc-q35-8.2,accel=kvm \
  -cpu host -smp cpus=$CPUS -m $MEMORY -enable-kvm \
  -device virtio-balloon-pci \
  \
  -drive file=$DISK,if=virtio,format=qcow2,cache.direct=on,aio=native \
  -device ide-cd,bus=ide.0,drive=cdrom0 \
  -drive id=cdrom0,file=$ISO_INSTALL,media=cdrom,if=none \
  -device ide-cd,bus=ide.1,drive=cdrom1 \
  -drive id=cdrom1,file=$ISO_VIRTIO,media=cdrom,if=none \
  \
  -drive if=pflash,format=raw,readonly=on,file=$OVMF_CODE \
  -drive if=pflash,format=raw,file=$OVMF_VARS \
  -chardev socket,id=chrtpm,path=$TPM_SOCK \
  -tpmdev emulator,id=tpm0,chardev=chrtpm \
  -device tpm-tis,tpmdev=tpm0 \
  \
  -netdev user,id=net0,hostfwd=tcp::55421-:44321 \
  -device virtio-net-pci,netdev=net0,romfile= \
  -vga virtio -display vnc=:$VNC_PORT \
  -no-reboot \
  -rtc base=localtime \
  -device qemu-xhci,id=xhci \
  -device usb-kbd -device usb-tablet \
  -monitor unix:$VM_DIR/monitor.sock,server,nowait \
  -qmp unix:$VM_DIR/qmp.sock,server,nowait \
  -pidfile $VM_DIR/vm.pid"
