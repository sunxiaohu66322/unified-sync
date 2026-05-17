# 抖店登录流程 - Playwright MCP远程操控

## 登录页信息
- URL: `https://fxg.jinritemai.com/login/common`
- 注意: `/author/login/account` 会404，不要用
- 首页URL: `https://fxg.jinritemai.com/` (有"登录抖店"链接)

## DOM结构（邮箱登录模式）

```
- generic [ref=e13]: 登录tab容器
  - generic [ref=e14]: 手机登录 (cursor=pointer)
  - generic [ref=e16]: 邮箱登录 (cursor=pointer)
- generic [ref=e17]: 表单容器
  - textbox "请输入邮箱" [ref=e111]
  - generic [ref=e115]: 密码容器
    - textbox "密码" [ref=e116]
    - img [ref=e119]: 密码可见切换
- button "登录" [ref=e31]: 初始disabled，填完表单+勾协议后激活
- generic [ref=e51]: 协议区
  - checkbox [ref=e55]: 用户协议+隐私条款
```

## 完整登录流程（MCP API调用序列）

```bash
# 1. 导航到登录页
curl -s -X POST http://192.168.0.107:9120/mcp/call \
  -H "Content-Type: application/json" \
  -d '{"server":"playwright","tool":"browser_navigate","arguments":{"url":"https://fxg.jinritemai.com/login/common"}}'

# 2. 切换到邮箱登录tab
curl -s -X POST http://192.168.0.107:9120/mcp/call \
  -H "Content-Type: application/json" \
  -d '{"server":"playwright","tool":"browser_click","arguments":{"target":"e16"}}'

# 3. 填写邮箱
curl -s -X POST http://192.168.0.107:9120/mcp/call \
  -H "Content-Type: application/json" \
  -d '{"server":"playwright","tool":"browser_type","arguments":{"target":"e111","text":"sundoudian00@163.com"}}'

# 4. 填写密码
curl -s -X POST http://192.168.0.107:9120/mcp/call \
  -H "Content-Type: application/json" \
  -d '{"server":"playwright","tool":"browser_type","arguments":{"target":"e116","text":"Yxh6557259"}}'

# 5. 勾选协议
curl -s -X POST http://192.168.0.107:9120/mcp/call \
  -H "Content-Type: application/json" \
  -d '{"server":"playwright","tool":"browser_click","arguments":{"target":"e55"}}'

# 6. 点击登录（触发GeeTest验证码）
curl -s -X POST http://192.168.0.107:9120/mcp/call \
  -H "Content-Type: application/json" \
  -d '{"server":"playwright","tool":"browser_click","arguments":{"target":"e31"}}'

# 7. 查看验证码状态
curl -s -X POST http://192.168.0.107:9120/mcp/call \
  -H "Content-Type: application/json" \
  -d '{"server":"playwright","tool":"browser_snapshot","arguments":{}}'
```

## GeeTest验证码DOM结构

验证码在iframe内弹出：
```
- iframe [ref=e143]:
  - generic [ref=f3e5]:
    - button [ref=f3e6]: 关闭按钮
    - generic [ref=f3e10]: "请完成下列验证后继续"
    - generic [ref=f3e11]:
      - img "basicImg" [ref=f3e12]: 背景图
      - img "actionImg" [ref=f3e14]: 拼图块
    - generic [ref=f3e16]:
      - generic [ref=f3e17]: "按住左边按钮拖动完成上方拼图"
      - img [ref=f3e22]: 滑块
    - generic [ref=f3e24]:
      - generic [ref=f3e26]: 刷新按钮
      - generic [ref=f3e31]: 反馈按钮
    - generic [ref=f3e40]: 验证码session ID
```

## 验证码处理方案

### 方案A：RDP手动（推荐）
1. 用`doudian_manager.py open 1 --show --write`启动可见Edge
2. RDP到3号(192.168.0.107)手动拖滑块
3. Cookie自动持久化到shop_01 User Data目录

### 方案B：Playwright MCP headed模式
1. 修改Playwright MCP启动参数为headed模式
2. 通过MCP操控浏览器，但滑块仍需手动或AI视觉识别
3. 适合后续已登录的页面操作

### 方案C：全自动（不推荐，成功率低）
1. 截取验证码图片（需解决base64超时问题）
2. 用视觉AI识别缺口位置
3. 模拟人类拖拽轨迹（加速度、抖动、回弹）
4. 极验行为检测很强，容易失败

## 后续流程（登录成功后）

1. 导航到服务市场: `https://fuwu.jinritemai.com/`
2. 搜索小猪工具并授权
3. 进入小猪管理器: `https://xiaozhu.huanhou.cn/c/combainSearch/index?q=Sealy&searchType=0`
