# Hermes Provider 调试记录 (3号Windows端)

## 问题：3号hermes chat -q 返回401

### 症状
```
🔐 Anthropic 401 — authentication failed.
   Endpoint: https://api.minimax.io/anthropic
   Error: HTTP 401: invalid api key
```

### 根因分析（5层剥洋葱）

#### 第1层：Endpoint错误
- 现象：请求去了 `api.minimax.io/anthropic`，不是 `api.minimaxi.com/v1`
- 原因：3号.env缺少 `MINIMAX_BASE_URL` 环境变量
- providers.py的minimax overlay定义 `base_url_env_var="MINIMAX_BASE_URL"`
- 没有此变量时，Hermes回退到硬编码默认值 `api.minimax.io/anthropic`
- 修复：在.env添加 `MINIMAX_BASE_URL=https://api.minimaxi.com/v1`

#### 第2层：API key无效
- 现象：endpoint修正后仍401，但错误格式变了（`authorized_error` vs `authentication_error`）
- 验证：从1号Linux端直接curl测试同一key → 也401
- 结论：**MiniMax API key本身已失效**，不是3号配置问题
- 关键发现：1号Hermes能正常工作是因为它用 **xfyun（讯飞）** 作为主provider，不走MiniMax

#### 第3层：transport协议错误
- 现象：即使key有效，Hermes也会用错误的协议
- providers.py定义 `minimax` overlay的 `transport="anthropic_messages"`
- 但 `api.minimaxi.com/v1` 是OpenAI兼容端点，需要 `chat_completions` transport
- `_detect_api_mode_for_url()` 只在URL以 `/anthropic` 结尾时才返回 `anthropic_messages`
- `api.minimaxi.com/v1` 不匹配，返回None，但overlay的transport仍覆盖了
- 修复：在config.yaml显式设 `api_mode: chat_completions`

#### 第4层：reasoning.provider指向不存在的provider
- config.yaml有 `reasoning.provider: MiniMax China`
- 但providers下没有定义 `MiniMax China`
- 修复：改为 `reasoning.provider: minimax`

#### 第5层：缺少type字段
- 3号config.yaml的minimax provider缺少 `type: minimax`
- 没有type时Hermes可能走默认anthropic解析路径
- 修复：添加 `type: minimax`

### 最终正确配置

```yaml
providers:
  minimax:
    name: MiniMax
    type: minimax
    api_mode: chat_completions
    base_url: https://api.minimaxi.com/v1
    api_key: ${MINIMAX_API_KEY}
    default_model: MiniMax-M2.7-highspeed
  xfyun:
    name: XFYun (iFLYTEK)
    type: openai
    api_key: cfe46d1764d812685df99001b70a2d7a:NDhkY2UxMWI2OGIwNTRiNWQyYWVhMTdl
    base_url: https://maas-coding-api.cn-huabei-1.xf-yun.com/v2
    models:
    - astron-code-latest
model:
  default: astron-code-latest
  provider: xfyun
  reasoning:
    model: astron-code-latest
    provider: xfyun
```

.env:
```
MINIMAX_API_KEY=<key>
MINIMAX_BASE_URL=https://api.minimaxi.com/v1
MINIMAX_CN_BASE_URL=https://api.minimaxi.com/v1
```

## SSH下hermes chat崩溃修复

### 症状
```
NoConsoleScreenBufferError: No console screen buffer
```
通过SSH执行 `hermes chat -q "..."` 时，Windows没有真正的控制台，prompt_toolkit的cprint调用崩溃。

### 修复
在Hermes源码中patch cprint为空操作。写PowerShell脚本SCP到Windows执行：

```powershell
$targetFile = "D:\Users\Administrator\HermesRPG\hermes-windows\hermes_cli\display.py"
$content = Get-Content $targetFile -Raw -Encoding UTF8
if (-not $content.Contains("_patched_cprint")) {
    $patch = @"

# Patch: no-op cprint for SSH/headless environments
def _patched_cprint(*args, **kwargs):
    pass
try:
    import hermes_cli.display as _disp
    _disp.cprint = _patched_cprint
except Exception:
    pass
"@
    $content = $content.TrimEnd() + "`n" + $patch
    Set-Content $targetFile -Value $content -Encoding UTF8 -NoNewline
    Write-Host "Patch applied successfully"
}
```

## 调试方法论

1. **先看endpoint** — 401错误先确认请求发到了哪里
2. **直接curl测试key** — 排除key本身的问题
3. **对比1号配置** — 1号能工作一定有原因，找出差异
4. **读源码** — providers.py的overlay定义是provider解析的真相来源
5. **环境变量 > config.yaml** — overlay的base_url_env_var优先级高于config.yaml的base_url
