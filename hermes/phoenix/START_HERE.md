# START_HERE — Phoenix V5.1 先看这里

你刚拿到 `phoenix-v5.1-release.zip`，先不要懵。

这个包不会“丢进终端就自己弹出来安装”。

你有两种安装方式：

---

## 方式 A：交给 Hermes 主模型安装（推荐）

如果你平时用 Hermes / 爱马仕，让主模型帮你装，操作是：

1. 把 `phoenix-v5.1-release.zip` 上传或放到你的电脑上。
2. 打开 Hermes。
3. 对 Hermes 说下面这段：

```text
我给你一个 Phoenix V5.1 安装包 phoenix-v5.1-release.zip。
请你按照压缩包里的 START_HERE.md 和 INSTALL_GUIDE.md 完整安装。
不要只解压。
必须执行安装器、Doctor、自愈、Auto-Fusion、Gateway restart、status --all。
API Key 需要我在终端现场输入，不准让我发到聊天里，不准输出明文 Key。
安装完成后按 DELIVERY_GUIDE.md 的模板汇报结果。
```

如果 Hermes 能看到文件，它会自己解压并执行。

如果 Hermes 看不到文件，你把 zip 的本机路径告诉它，例如：

```text
安装包在 ~/Downloads/phoenix-v5.1-release.zip，请解压并安装。
```

---

## 方式 B：自己在终端安装

### macOS / Linux

假设 zip 在下载目录：

```bash
cd ~/Downloads
unzip phoenix-v5.1-release.zip
cd phoenix-v5.1-release
bash install.sh
```

### Windows PowerShell

```powershell
cd $env:USERPROFILE\Downloads
Expand-Archive .\phoenix-v5.1-release.zip -DestinationPath .\phoenix-v5.1-release -Force
cd .\phoenix-v5.1-release
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

---

## 安装时会不会自动弹使用说明？

不会自动弹网页。

安装器会在终端里提示：

- 正在安装什么
- 需要输入哪些模型配置
- API Key 隐藏输入
- Doctor 是否通过
- Gateway 是否重启
- 安装完成后该看哪些文档

文档都在解压目录里，也会安装到：

```text
~/.hermes/phoenix/
```

---

## 安装完看哪份文档？

| 你想做什么 | 看哪份 |
|---|---|
| 不知道这个包怎么交付 | `DELIVERY_GUIDE.md` |
| 要安装 | `INSTALL_GUIDE.md` |
| 装完怎么用 | `USER_GUIDE.md` |
| 想看架构 | `ARCHITECTURE.md` |

---

## 安装完必须验收

```bash
python3 ~/.hermes/phoenix/doctor.py --verify
python3 ~/.hermes/phoenix/auto_fusion.py --report
hermes gateway status
hermes status --all
```

看到下面结果，代表安装融合层通过：

```text
SUMMARY PASS
融合度: 100%
Gateway running
```

Telegram / 飞书 / 微信如果显示 `not configured`，说明还没配置平台 Token，不是 Phoenix 安装失败。

---

## 一句话

不要把 zip “丢到终端”。

正确做法是：

```text
解压 zip → 进入目录 → bash install.sh
```

或者：

```text
把 zip 路径告诉 Hermes 主模型 → 让它按 START_HERE.md + INSTALL_GUIDE.md 安装
```
