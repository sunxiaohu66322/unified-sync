# Session 0 登录问题调试记录

## 日期: 2026-05-07

## 问题描述
抖店Cookie过期，需要重新登录。9224端口的Edge运行在Session 0（NSSM服务启动），GeeTest验证码弹窗对RDP用户不可见。

## 尝试的方案及结果

### 方案1: PowerShell Start-Process
```bash
ssh Administrator@192.168.0.107 "powershell -Command \"Start-Process 'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe' -ArgumentList '...'\""
```
**结果**: Edge启动在Session 0 (SI=0)，窗口不可见。进程存在但RDP桌面看不到。

### 方案2: cmd /c start
```bash
ssh Administrator@192.168.0.107 "cmd /c start msedge ..."
```
**结果**: 同样Session 0。SSH远程执行的所有GUI启动都在Session 0。

### 方案3: schtasks /IT（成功）
```bash
schtasks /create /tn OpenShop01 /tr "cmd /c start msedge --user-data-dir=... https://fxg.jinritemai.com/login/common" /sc once /st 00:00 /ru Administrator /rp Herm3s_W1nRM_2026! /f /it
schtasks /run /tn OpenShop01
```
**结果**: Edge进程出现在Session 1 (SI=1)，RDP桌面可见！Session 1进程数从12增到31。

### 方案4: BrowserClaw CDP操控（部分成功）
BrowserClaw可以连接9224端口的Edge并操作页面，但：
- `evaluate()` 对复杂JS表达式返回undefined
- 没有tab切换API
- 适合已登录后的页面操作，不适合登录流程（验证码不可见）

## 关键发现

1. **schtasks /IT 是唯一可靠方案**，让Edge出现在Session 1
2. **/ST 00:00 早于当前时间会警告但不影响 /run**
3. **每个店铺需要独立的计划任务名**（OpenShop01, OpenShop02...）
4. **User Data目录路径中的空格需要用`\ `转义**在schtasks /tr中

## 登录账号

| # | 邮箱 | 状态 |
|---|------|------|
| 1 | sundoudianqijian01@163.com | 待登录 |
| 2 | sundoudian10@163.com | 已验证(企业选择→抖店工作台) |

## BrowserClaw evaluate问题

```python
# 这样返回undefined:
bc._call('evaluate', expr="""() => {
    return {key: 'value'};
}""")

# 原因: BrowserClaw的evaluate只支持单表达式
# 解决: 用Playwright CDP的page.evaluate()代替
```
