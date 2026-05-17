---
name: browser-unified-cdp
description: 所有浏览器MCP工具统一连接9222端口CDP，共享同一个Chrome实例和登录态
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 7239d950-da48-4ab4-8a76-8cdb27f1dc92
---

所有浏览器自动化工具必须连接同一个Chrome实例，不要各自启动新浏览器。

**Why:** 用户登录拼多多等网站后，如果playwright/chrome-devtools各自启动无头Chrome，登录态丢失，操作的不是同一个页面。

**How to apply:**
- chrome-devtools: `--cdp-url http://localhost:9222`（去掉 `--headless --isolated`）
- playwright: `--cdp-endpoint http://localhost:9222`
- mcpbrowser: 本身就用9222端口，无需改动
- MCPBrowser启动的Chrome参数: `--remote-debugging-port=9222 --user-data-dir=C:\Users\Administrator\AppData\Local\MCPBrowser\ChromeDebug`
- 配置文件位置: `C:\Users\Administrator\.claude\mcp.json`

**注意:** 配置改动后需要重启Claude Code会话才能生效。日常使用的Chrome如果要被MCP工具连接，启动时也必须带 `--remote-debugging-port=9222`。