# 开机卡顿诊断参考

## 真实案例：2026-05-08 1号Linux启动卡顿10+分钟

### 症状
- 重启后开机出现密码界面（用户称设的无密码）
- 进入系统后卡顿近10分钟才恢复正常

### 根因1：light-locker强制锁屏

Xfce桌面安装了light-locker，即使自动登录也会在启动时弹出锁屏要求输入密码。
dmesg中light-locker反复触发int3断点异常（libglib-2.0.so），运行不稳定。

auth.log证据：
```
polkit-agent-helper-1: pam_unix(polkit-1:auth): auth could not identify password for [simon]
su: pam_unix(su-l:auth): auth could not identify password for [simon]
```

修复：`sudo apt remove light-locker`

### 根因2：坏盘sdd导致systemd挂载超时

**磁盘**：/dev/sdd (WDC WD5000AAKX-0, 465.8G) 挂载在 /mnt/court_storage

**SMART数据**：
- Current_Pending_Sector = 19（不可读扇区等待重分配）
- Offline_Uncorrectable = 24（不可纠正扇区）
- smartd每30分钟报告一次

**dmesg证据**（44次）：
```
ata4.00: failed command: READ DMA EXT
sd 3:0:0:0: [sdd] Sense Key: Medium Error
sd 3:0:0:0: [sdd] Add. Sense: Unrecovered read error - auto reallocate failed
I/O error, dev sdd, sector XXX op 0x0:(READ)
```

**systemd超时链条**：
```
11:21:04 Job dev-disk-by-uuid-41503597.../start timed out.  (等待~4分钟)
11:21:04 Dependency failed for systemd-fsck@dev-disk-by-uuid-41503597...
11:21:04 Dependency failed for mnt-court_storage.mount
11:35:14 Job dev-disk-by-uuid-41503597.../start timed out.  (第二次超时，又~14分钟)
```

注意：fstab中当前UUID=46c341ee是正确的，但systemd还在等待旧UUID 41503597。
可能是之前的fstab条目残留或systemd mount unit缓存了旧UUID。

**fstab当前配置**：
```
UUID=46c341ee-b211-43be-84b2-1b907b4e1a4a /mnt/court_storage ext4 defaults,nofail,x-systemd.automount 0 2
```

### 根因3：OOM Killer

grep进程被OOM杀掉（占15GB匿名内存），16GB内存跑Docker+ChromaDB+多Hermes进程内存紧张。

### 根因4：服务崩溃循环

以下服务每5-10秒崩溃重启一次，消耗CPU和I/O：
- hermes-watchdog.service（stdout文件不存在）
- humans-monitor.service
- codepilot-frontend.service
- phoenix-daemon.service

### 修复步骤

1. 查找并删除旧UUID引用：`sudo grep -r "41503597" /etc/fstab /etc/systemd/`
2. 停止崩溃服务：`sudo systemctl stop/disable hermes-watchdog humans-monitor codepilot-frontend phoenix-daemon`
3. 卸载light-locker：`sudo apt remove light-locker`
4. 备份sdd数据并计划换盘
5. 用badblocks做完整坏道扫描：`badblocks -sv /dev/sdd`

### 诊断命令速查

```bash
# 启动超时
sudo journalctl -b 0 | grep -iE "timed out|dependency failed"

# fstab UUID校验
for uuid in $(grep UUID /etc/fstab | awk '{print $1}' | sed 's/UUID=//'); do
  [ ! -e "/dev/disk/by-uuid/$uuid" ] && echo "STALE: $uuid"
done

# 磁盘坏道
sudo smartctl -A /dev/sdX | grep -iE "Reallocated|Pending|Offline_Uncorrectable"
sudo dmesg | grep -iE "I/O error|UNC|Medium Error"

# 服务崩溃循环
sudo journalctl -b 0 | grep "Failed with result" | sort | uniq -c | sort -rn | head -10

# 锁屏问题
dmesg | grep light-locker
```
