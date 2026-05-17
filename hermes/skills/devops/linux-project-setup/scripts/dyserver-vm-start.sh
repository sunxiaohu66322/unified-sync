#!/bin/bash
# DyServer VM 启动脚本 - QEMU/KVM + VNC + UEFI + TPM 2.0
# 用途：启动Win11 LTSC虚拟机，跑DyServer.exe
# 用法：./scripts/dyserver-vm-start.sh
VM_DIR="/mnt/hdd/dyserver-vm"
VNC_PORT=${VNC_PORT:-2}
MEMORY=${MEMORY:-2048}
CPUS=${CPUS:-2}

set -e

# 清理旧socket和PID
rm -f "$VM_DIR/monitor.sock" "$VM_DIR/qmp.sock" "$VM_DIR/vm.pid"

# 创建TPM目录并启动swtpm
mkdir -p "$VM_DIR/tpm"
swtpm socket \
  --tpmstate dir="$VM_DIR/tpm" \
  --ctrl type=unixio,path="$VM_DIR/tpm/swtpm.sock" \
  --tpm2 \
  --log level=20 &

# 创建OVMF vars（仅首次需要，但每次启动都要有可写的vars文件）
if [ ! -f "$VM_DIR/ovmf_vars.fd" ]; then
  cp /usr/share/ovmf/OVMF.fd "$VM_DIR/ovmf_vars.fd"
fi

# 启动QEMU（使用sg kvm获取/dev/kvm访问权限）
exec sg kvm -c "qemu-system-x86_64 \
  -name 'DyServer-Win11' \
  -machine pc-q35-8.2,accel=kvm \
  -cpu host \
  -smp cpus=$CPUS \
  -m $MEMORY \
  -enable-kvm \
  -device virtio-balloon-pci \
  -drive file=$VM_DIR/disk.qcow2,if=virtio,format=qcow2,cache.direct=on,aio=native \
  -drive file=$VM_DIR/win11.iso,media=cdrom,index=0 \
  -drive file=$VM_DIR/virtio-win.iso,media=cdrom,index=1 \
  -drive if=pflash,format=raw,readonly=on,file=/usr/share/ovmf/OVMF.fd \
  -drive if=pflash,format=raw,file=$VM_DIR/ovmf_vars.fd \
  -tpmdev socket,id=tpm0,path=$VM_DIR/tpm/swtpm.sock \
  -device tpm-tis,tpmdev=tpm0 \
  -netdev user,id=net0,hostfwd=tcp::55421-:44321,hostfwd=tcp::55422-:44322,hostfwd=tcp::55423-:44323 \
  -device virtio-net-pci,netdev=net0,romfile= \
  -vga virtio \
  -display vnc=:$VNC_PORT \
  -boot order=dc \
  -boot menu=on \
  -machine kernel_irqchip=split \
  -no-reboot \
  -rtc base=localtime \
  -device qemu-xhci,id=xhci \
  -device usb-kbd \
  -device usb-tablet \
  -monitor unix:$VM_DIR/monitor.sock,server,nowait \
  -qmp unix:$VM_DIR/qmp.sock,server,nowait \
  -pidfile $VM_DIR/vm.pid"
