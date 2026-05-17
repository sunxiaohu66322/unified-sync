# 反检测技术路线研究

调研时间：2026-05-07

## 核心结论

当前 playwright-stealth（JS注入）对抖店够用，但若未来平台升级反爬（如reCAPTCHA v3），需升级到源码级方案。

## 三种方案对比

### 1. JS注入（当前方案：playwright-stealth）
- 原理：运行时修改 navigator.webdriver 等属性
- reCAPTCHA v3 评分：0.1-0.5
- 优点：零成本，pip install 即用
- 缺点：高级检测可识别（TLS指纹、JA3N不匹配）
- 适用：国内电商平台（抖店、拼多多），目前反爬未达国际水平

### 2. 源码级Chromium补丁（ocbot路线）
- 项目：https://github.com/instry/ocbot （335⭐，MIT）
- 原理：修改Chromium C++源码，149个补丁
- reCAPTCHA v3 评分：0.9
- 优点：最强反检测，内核级修改
- 缺点：
  - 维护成本极高（Chromium升级后补丁全废）
  - 绑定OpenClaw生态（与我们的Phoenix/MiniMax不兼容）
  - Windows支持仅Preview
  - 未验证国内电商场景
- 可行路径：提取其patches，编译自定义Chromium，Playwright指定executable path连接

### 3. 现成源码级方案（CloakBrowser）
- 项目：https://github.com/CloakHQ/CloakBrowser
- 安装：pip install cloakbrowser
- reCAPTCHA v3 评分：0.9
- 优点：100% Playwright API兼容，开箱即用
- 缺点：只做反检测，无Agent逻辑；商业产品可能收费
- API示例：
  ```python
  from cloakbrowser.stealth import launch
  browser = await launch(humanize=True)
  page = await browser.new_page()
  ```

## 改进路线建议

**短期**：试用 CloakBrowser 替换 playwright-stealth，验证抖店场景效果
**中期**：评估 ocbot patches 移植可行性（fork + 自编译Chromium + Playwright连接）
**长期**：维护自己的 stealth Chromium，针对国内电商平台定制

## 关键参考数据

| 检测项 | playwright-stealth | CloakBrowser | ocbot |
|--------|-------------------|--------------|-------|
| reCAPTCHA v3 | 0.1-0.5 | 0.9 | 0.9 |
| Cloudflare Turnstile | Fail | Pass | Pass |
| navigator.webdriver | false(JS) | false(C++) | false(C++) |
| TLS指纹 | 不匹配 | 匹配Chrome | 匹配Chrome |
| Playwright兼容 | 原生 | 原生 | 需改造 |
