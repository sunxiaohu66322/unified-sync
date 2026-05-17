# .NET Framework 在 Wine 中的安装

## 安装命令

```bash
export DISPLAY=:1
export WINEPREFIX=/home/simon/.wine
winetricks -q dotnet461
```

## 安装过程详解

winetricks dotnet461 会自动执行以下步骤：
1. 安装 dotnet45（基础版本）
2. 升级到 dotnet46
3. 升级到 dotnet461（最终版本 4.6.01055）

### 关键阶段日志

```
# 阶段1: dotnet45 安装
Preparing: C:\...\Windows6.1-KB958488-v6001-x86.msu
Preparing: C:\...\netfx_Full.mzz
exit status 194 - normal, user selected 'restart later'

# 阶段2: DLL覆盖
Using native override for following DLLs: mscoree
Executing wine C:\windows\syswow64\regedit.exe /S override-dll.reg

# 阶段3: Windows版本设置
Setting Windows version to 2003  # 临时，为了.NET 4.5兼容
Then: winecfg -v win7            # 最终设为Win7

# 阶段4: dotnet46 安装
Executing wine NDP46-KB3045557-x86-x64-AllOS-ENU.exe /q /c:install.exe /q

# 阶段5: dotnet461 升级
Executing wine NDP461-KB3102436-x86-x64-AllOS-ENU.exe /sfxlang:1027 /q /norestart
```

## 耗时

- 总耗时约 25-30 分钟（1号Linux i5-4590 + 机械硬盘）
- dotnet461 阶段最慢，CPU 100%，约10-15分钟
- 大量文件解压（LocalizedData.xml 等多语言资源）

## 验证

```bash
wine reg query "HKLM\\SOFTWARE\\Microsoft\\NET Framework Setup\\NDP\\v4\\Full" /v Version
# 期望输出: Version    REG_SZ    4.6.01055
```

## 常见错误（可忽略）

```
# ntlm_auth 未找到 — 非致命
err:winediag:ntlm_check_version ntlm_auth was not found
err:ntlm:ntlm_LsaApInitializePackage no NTLM support

# OLE COM注册失败 — 非致命，.NET安装过程中的正常现象
err:ole:com_get_class_object class {2b72133b-3f5b-4602-8952-803546ce3344} not registered
err:ole:ifproxy_release_public_refs IRemUnknown_RemRelease failed with error 0x800706be
```

## Wine Prefix 大小

安装完 .NET 4.6.1 后约 2.3GB。

## 如果需要重装

```bash
# 清空prefix
rm -rf ~/.wine

# 重新初始化
DISPLAY=:1 WINEPREFIX=~/.wine wineboot --init

# 重装.NET
DISPLAY=:1 WINEPREFIX=~/.wine winetricks -q dotnet461
```

## 缓存位置

winetricks 下载的安装包缓存在 `~/.cache/winetricks/`，重装时不需要重新下载。
如果下载失败（SSL问题），可以手动下载放到缓存目录。
