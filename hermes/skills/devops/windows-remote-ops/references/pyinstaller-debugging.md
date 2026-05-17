# PyInstaller 调试与源码修复工作流

当一个Windows上的Python程序是PyInstaller打包的（.exe），且运行时出现bug无法直接修复源码时，按以下流程操作。

## 典型场景

start.exe 是PyInstaller打包的jianchang512/stt语音识别程序，运行时报 `raw_subtitles referenced before assignment`。无法修改exe，需提取源码或下载上游修复。

## 工作流

### Step 1: 提取PyInstaller打包内容

```bash
# 安装提取工具（Linux端）
pip install --break-system-packages pyinstxtractor-ng

# 从Windows复制exe到Linux
# 方法1: SCP先到用户目录
scp Administrator@192.168.0.107:'F:\stt-20250805\start.exe' /tmp/start.exe

# 方法2: 用PowerShell复制到用户目录再SCP
ssh ... "Copy-Item F:\stt-20250805\start.exe C:\Users\Administrator\start.exe"
scp ...:C:/Users/Administrator/start.exe /tmp/start.exe

# 提取
cd /tmp && pyinstxtractor-ng start.exe
# 输出: start.exe_extracted/ 目录
```

### Step 2: 定位关键源码文件

PyInstaller打包后，Python源文件变成.pyc（字节码）在以下位置：
- 顶层源码: `start.exe_extracted/start.pyc`
- 依赖库: `start.exe_extracted/PYZ.pyz_extracted/` (需要从PYZ.pyz解压)

```bash
# 查看提取的顶层pyc文件
ls -la /tmp/start.exe_extracted/*.pyc

# 查找特定模块（如stslib）
find /tmp/start.exe_extracted -name "*stslib*" -o -name "*cfg*" 2>/dev/null
```

### Step 3: 用xdis反编译字节码

Python 3.12的dis模块无法读取Python 3.10字节码。用xdis处理跨版本：

```python
# xdis加载pyc（返回值是8元素元组，不是7元素）
from xdis import load_module

result = load_module('/tmp/start.exe_extracted/start.pyc')
version, timestamp, magic_int, co, is_pypy, source_size, sip_hash, _ = result
# Python version: (3, 10)
# co 是代码对象，co.co_name 是函数名
# co.co_consts 是常量，co.co_varnames 是局部变量

# 查看函数名
for c in co.co_consts:
    if hasattr(c, 'co_name'):
        print(c.co_name)

# 查看字符串常量（找API端点、错误消息、关键变量名）
for c in co.co_consts:
    if isinstance(c, str):
        print(repr(c))
```

**⚠️ xdis 6.3.0 API变化**: `load_module()` 返回8元素元组（不是文档说的7元素），第8个元素是 `_`。旧版xdis可能返回7元素。

### Step 4: 搜索上游源码

从字节码字符串常量中找到关键标识符（如函数名、API路径、错误消息），在GitHub搜索源码：

```bash
# 从字节码中找到的关键字符串
grep "raw_subtitles" /tmp/start.exe_extracted/start.pyc --text 2>/dev/null
# 或用xdis提取字符串常量

# GitHub搜索
curl -sL "https://api.github.com/search/code?q=raw_subtitles+repo:jianchang512/stt" 2>&1 | head -50
```

本例中找到: `jianchang512/stt` (4.5k星开源项目)，commit `7dd439eb` 修复了raw_subtitles初始化问题。

### Step 5: 下载并部署上游修复

```bash
# 下载最新源码
curl -sL "https://raw.githubusercontent.com/jianchang512/stt/refs/heads/main/start.py" -o /tmp/start_new.py
curl -sL "https://raw.githubusercontent.com/jianchang512/stt/refs/heads/main/stslib/__init__.py" -o /tmp/stslib/__init__.py
curl -sL "https://raw.githubusercontent.com/jianchang512/stt/refs/heads/main/stslib/cfg.py" -o /tmp/stslib/cfg.py
curl -sL "https://raw.githubusercontent.com/jianchang512/stt/refs/heads/main/stslib/tool.py" -o /tmp/stslib/tool.py

# 上传到Windows（先SCP到用户目录，再Python移动）
scp /tmp/start_new.py ...:C:/Users/Administrator/start.py
scp /tmp/stslib/__init__.py ...:C:/Users/Administrator/stslib_init.py
scp /tmp/stslib/cfg.py ...:C:/Users/Administrator/stslib_cfg.py
scp /tmp/stslib/tool.py ...:C:/Users/Administrator/stslib_tool.py

# 在Windows上创建stslib目录并复制
ssh ... "cmd /c mkdir F:\stt-20250805\stslib 2>nul"
ssh ... "cmd /c copy C:\Users\Administrator\stslib_init.py F:\stt-20250805\stslib\__init__.py /Y"
ssh ... "cmd /c copy C:\Users\Administrator\stslib_cfg.py F:\stt-20250805\stslib\cfg.py /Y"
ssh ... "cmd /c copy C:\Users\Administrator\stslib_tool.py F:\stt-20250805\stslib\tool.py /Y"
ssh ... "cmd /c copy C:\Users\Administrator\start.py F:\stt-20250805\start.py /Y"
```

### Step 6: 处理缺失依赖

如果运行 `python start.py` 报 `ModuleNotFoundError`，检查是否缺少可选依赖：

```python
# opencc是可选的，可以patch掉
# 编辑 cfg.py，将:
#   from opencc import OpenCC
# 改为:
#   # from opencc import OpenCC  # optional
# 同时:
#   cc = None  # OpenCC not available
```

### Step 7: 切换到Python源码运行

```bash
# 停止旧的 start.exe
ssh ... "taskkill /F /IM start.exe"

# 启动新的 Python 源码版本
ssh ... "powershell -Command \"Start-Process python -ArgumentList start.py -WorkingDirectory 'F:\stt-20250805' -WindowStyle Hidden\""

# 验证启动成功
sleep 3
ssh ... "netstat -ano | findstr 9977"
```

## 关键教训

1. **PyInstaller打包的exe有bug时，优先找上游源码** — 用xdis从字节码提取关键字符串，GitHub搜索定位上游项目
2. **xdis 6.3.0 的 load_module() 返回8元素元组** — 文档说7元素，实际是8元素，第8个是 `_`
3. **PowerShell文件操作不可靠时用Python** — `python shutil.copy2()` 比 `Copy-Item` / `cmd /c copy` 可靠
4. **PowerShell HEREDOC字符串会解析失败** — 用 `Set-Content` 加多行字符串在SSH远程执行时会失败，改用Python写文件
5. **opencc等可选依赖可以patch掉** — 不影响核心功能
