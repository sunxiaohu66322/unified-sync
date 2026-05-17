# PW Recorder 录制器质量评估与使用指南

## 工具位置
- 项目目录: `D:\Users\Administrator\pw-recorder\`
- 录制文件输出: `D:\Users\Administrator\pw-recorder\recordings\`
- 桌面快捷方式: PW Recorder
- 技术栈: PyQt5浮动面板 + Playwright + JS注入录制

## 录制文件格式
每次录制生成两个文件（同名不同后缀）：
- `.json` — 结构化数据，每步包含 action/selector/tag/value/label/text/href/key/input_type/checked/url/timestamp
- `.py` — 可运行的Playwright脚本（直接从JSON转换，质量同JSON）

## 质量评估（2026-05-13实测）

### 实测案例：下载店铺商品库信息
- 录制文件: `recording_20260513_163711.json`
- 总步数: 48步
- 有效操作: 7步（14.6%）
- navigate噪音: 41步（85.4%）

### 三大致命问题

#### 1. navigate噪音占85%+
SPA页面每次路由变化都被录成navigate事件。抖店后台是React SPA，页面内导航（如点击菜单跳转）会触发大量无意义的navigate记录。

**实测数据**：48步中41步是重复的navigate到同一个login URL，完全无用。

#### 2. selector极度脆弱
录制器生成的selector主要是nth-of-type链：
```
div:nth-of-type(1) > div > div:nth-of-type(5) > div:nth-of-type(4) > div:nth-of-type(2) > ...
```
这种selector：
- 抖店改个布局就全挂
- 不同店铺的页面结构可能略有差异
- 同一店铺不同时间DOM结构可能变化

**稳定selector（可用）**：
- `input[name="email"]` — 邮箱输入框
- `input[name="password"]` — 密码输入框
- `#rc-tabs-0-tab-all` — "全部"tab
- `#exportSearchedGoods` — "导出查询商品"按钮

**不稳定selector（不可用）**：
- 所有nth-of-type链超过3层的
- 依赖div层级的click目标

#### 3. 登录流程不该录制
12个店铺已有独立User Data目录和Cookie保活机制。自动化应该：
- 用已有登录态直接操作（launch_persistent_context）
- 不需要每次重新登录
- 录制的登录步骤（邮箱/密码/checkbox/验证码）对其他店铺无意义

## 正确使用方式

### 录制文件的价值
录制文件**不是**可直接执行的脚本，而是**业务逻辑的参考**：
1. 从JSON中提取有效操作（过滤navigate噪音）
2. 识别操作的业务含义（点击了什么、输入了什么）
3. 用稳定selector替换脆弱selector
4. 结合已有登录态（User Data）重写脚本

### 从录制文件提取业务逻辑的方法
1. 过滤所有action=navigate的步骤
2. 只保留click/fill/keypress/check等实际操作
3. 用text/label字段理解操作含义（注意：中文可能乱码，需结合上下文推断）
4. 用href字段识别导航目标（比navigate步骤更可靠）
5. 用input_type和name属性找稳定selector

### 实测案例提取的有效操作序列
| 步骤 | 动作 | 含义 | 稳定selector |
|------|------|------|-------------|
| 3 | click | 点击"邮箱登录" | ❌ nth-of-type链 |
| 14 | fill | 输入邮箱 | ✅ input[name="email"] |
| 30 | fill | 输入密码 | ✅ input[name="password"] |
| 32 | click | 勾选协议checkbox | ❌ nth-of-type链 |
| 33 | click | 点击"登录"按钮 | ❌ nth-of-type链 |
| 43 | click | 点击"商品管理" | ❌ 但href=https://fxg.jinritemai.com/ffa/g/list 可直接导航 |
| 45 | click | 点击"全部"tab | ✅ #rc-tabs-0-tab-all |
| 47 | click | "导出查询商品" | ✅ #exportSearchedGoods |
| 48 | click | "导出"确认 | ❌ nth-of-type链 |

### 重写脚本的最佳实践
1. **跳过登录**：用launch_persistent_context加载User Data
2. **直接导航**：用URL替代点击菜单（如`page.goto("https://fxg.jinritemai.com/ffa/g/list")`）
3. **稳定selector**：只使用id/name/data-testid/aria-label定位
4. **文本定位**：不稳定selector时用`page.get_by_text("导出")`或`page.get_by_role("button", name="导出")`
5. **等待策略**：每个操作后加`page.wait_for_load_state("networkidle")`或`page.wait_for_selector()`
6. **错误处理**：try/except + 截图保存 + 重试逻辑

## 中文乱码问题
录制器输出的text/label字段中文显示为乱码（如"閭鐧诲綍"应为"邮箱登录"，"瀵煎嚭鏌ヨ鍟嗗搧"应为"导出查询商品"）。
原因：JS注入脚本在Windows上编码处理不当。
解决方案：不依赖text字段，用selector和上下文推断操作含义。

## 录制器改进建议（给Claude Code参考）
1. 去重逻辑需加强：连续相同URL的navigate应合并
2. selector生成应优先使用id/name/aria-label，nth-of-type作为最后手段
3. SPA路由变化不应录为navigate（或至少标记为"auto-navigate"）
4. 中文编码需修复（UTF-8编码问题）
5. 应支持指定User Data目录启动浏览器（复用已有登录态）
