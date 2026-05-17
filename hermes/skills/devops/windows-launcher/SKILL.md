---
name: windows-launcher
version: 1.0
description: Windows项目启动器生成规则——每次创建/部署项目时自动生成BAT+桌面快捷方式+PythonLauncher注册
trigger: 创建新项目完成时、用户要求生成启动器时、部署Python项目到Windows时
---

# Windows项目启动器生成规则

每次在Windows 3号节点创建或部署新项目时，必须自动生成以下3种启动方式：

## 1. PythonW启动器（项目目录内，替代VBS/BAT）

文件名格式：`{项目中文描述}.pyw`
- pythonw启动Python GUI程序**完全不弹黑框**，而VBS在这个Windows环境经常静默失效
- 写法最简单：`subprocess.Popen(['python', 'main.py'])` 或直接双击.pyw

pyw模板（`启动.pyw`）：
```python
import subprocess, os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
subprocess.Popen([sys.executable, 'douyin_downloader_main.py'],
                creationflags=subprocess.CREATE_NO_WINDOW)
```

**不要用VBS** — 在这台Windows 3号节点(192.168.0.107)上VBS静默失效，`.pyw`是可靠替代。

**不要用BAT** — BAT必然弹cmd黑框且不能关闭。

## 2. 桌面快捷方式（.lnk）

创建到 `G:\Users\Administrator\Desktop\`（不是C盘！3号节点桌面重定向到G盘）。

**关键：快捷方式直接指向pythonw.exe，不要指向.pyw文件！** Python Launcher(py.exe)会误读中文.pyw文件名且可能用错误Python版本（如Python314而非311）。

正确做法：
```powershell
$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut("G:\Users\Administrator\Desktop\{项目简称}.lnk")
$Shortcut.TargetPath = "C:\Python311\pythonw.exe"
$Shortcut.Arguments = "D:\SimonApp\{项目文件夹}\main_script.py"
$Shortcut.WorkingDirectory = "D:\SimonApp\{项目文件夹}"
$Shortcut.IconLocation = "C:\Python311\python.exe,0"
$Shortcut.Description = "{项目完整描述}"
$Shortcut.Save()
```

错误做法（会导致"Unable to create process"错误）：
```powershell
# 错误：指向中文.pyw文件
$Shortcut.TargetPath = "D:\SimonApp\{项目}\启动.pyw"
```

**中文文件名陷阱**：PowerShell创建.lnk时中文文件名可能乱码导致快捷方式无效。用英文文件名（如`DouyinDownloader.lnk`）更可靠。

.lnk文件可以右键"固定到任务栏"，.pyw/VBS/BAT文件不行。

## 3. PythonLauncher注册

注册到 `D:\SimonApp\core\python_launcher_cs\publish_final\config.json`：
```python
new_project = {
    "Name": "{项目简称}",
    "Icon": "{2字母缩写}",
    "Path": r"{项目路径}",
    "Command": "{启动命令}",
    "Description": "{项目中文描述} - {关键特性}",
    "GroupName": None,
    "ClickCount": 0,
    "LastUsed": "{ISO日期}",
    "ChatEnabled": False,
    "SystemPrompt": None,
    "KeepAlive": False,
    "CheckInterval": 5
}
# 添加到 config["Groups"][0]["Projects"]  # "常用"分组
```

## 命名规则

- VBS文件名 = 项目中文描述
- 桌面.lnk名称 = 项目简称（短一点，桌面空间有限）
- 格式：`{核心功能}-{关键特性1}+{特性2}`
- 必须让人一看就知道这是什么、能干什么
- 禁止使用：启动、start、run、launch 等无意义名称

## 关于任务栏

- VBS/BAT文件不能直接钉到任务栏
- .lnk快捷方式可以右键→固定到任务栏
- PythonLauncher.exe 已在任务栏，注册后从那里启动也行
- 如果需要自定义图标，用 Resource Hacker 给 .lnk 设置 .ico

## 关于黑框问题

- BAT启动Python GUI程序必然弹出cmd黑框，且不能关闭
- VBS在这个Windows 3号节点上经常静默失效，不可靠
- .pyw（pythonw）是最可靠的无黑框方案：**完全不弹任何窗口**
- 所以GUI程序统一用.pyw启动，不要用BAT或VBS

## 关键陷阱

1. **桌面路径是G盘**：`G:\Users\Administrator\Desktop\`，不是C盘。%USERPROFILE%是C:\Users\Administrator但桌面被重定向到G盘。
2. **Python Launcher(py.exe)不可靠**：它会误读中文.pyw文件名，且可能用错误Python版本。快捷方式必须直接指向pythonw.exe。
3. **中文.lnk文件名**：PowerShell创建含中文的.lnk文件名可能乱码。用英文文件名更可靠。
4. **Python路径**：3号节点是`C:\Python311\python.exe`（3.11.9），不是314。
5. **PowerShell COM创建快捷方式在SSH下可能卡住**：`New-Object -ComObject WScript.Shell` + `CreateShortcut()` 通过SSH执行时可能超时。替代方案：写Python脚本在Windows本地执行COM操作（`subprocess.run(["powershell", "-File", "script.ps1"])`），或写VBScript（`cscript //nologo script.vbs`）。注意Python脚本可能执行成功但SSH超时——先检查快捷方式是否已创建再重试。
6. **录制器/交互工具必须用python.exe**：有`input()`交互的脚本不能用pythonw.exe（不弹终端，input()会失败）。只有纯后台服务（如MCP Server）才用pythonw.exe。
