# BrowserClaw 浏览器自动化 5步改进方案 — 审查结论

**日期**: 2026-05-07
**审查工具**: DeepSeek v4-pro, max reasoning
**方案来源**: ocbot项目分析 + 现有BrowserClaw Bridge v3

---

## Step1: 精简大页面（快照压缩）

### 方案状态
**✅ 已定稿，实施中**

### 审查历程
- v1: 4个过滤策略 → 5个🔴致命漏洞
- v2: 截断+原生过滤+分步获取+标签增强+ref重映射 → 3个🔴致命漏洞
- v3: 聚焦最小可行（不做ref重映射）→ 2个🔴致命漏洞（分页一致性+标签增强清理）
- **v4: 快照会话+分页+try-finally+滚动快照回顶** → 0🔴✅通过

### 最终方案
1. **快照会话**：一次获取缓存，分页基于缓存
2. **标签增强**：JS从DOM提取label信息，不修改DOM（绕过_snapshotForAI trim bug）
3. **滚动快照**：保存/恢复滚动位置
4. **分页**：按heading/landmark分割

### 关键实现（Node.js Bridge v3）
```javascript
case 'enhancedSnapshot': {
  // Step1: 标准 snapshot
  const snapResult = await page.snapshot({ timeout });
  const snapObj = JSON.parse(snapResult);
  const refs = snapObj.refs || {};
  
  // Step2: JS提取DOM增强信息（不修改DOM）
  const enhancedInfo = await page.evaluate(() => {
    const result = [];
    document.querySelectorAll('input, button, a, [role]').forEach(el => {
      let label = el.getAttribute('aria-label') || el.getAttribute('placeholder');
      if (!label && el.tagName === 'BUTTON') label = el.textContent.trim().substring(0, 50);
      // ... 更多策略
      if (label) result.push({ tag: el.tagName, label, text: el.textContent.trim().substring(0, 50) });
    });
    return result;
  });
  
  // Step3: 在Node.js层合并增强信息到refs
  const enhancedRefs = {};
  for (const [ref, info] of Object.entries(refs)) {
    enhancedRefs[ref] = {
      ...info,
      label: enhancedInfo.find(e => nameMatch(info, e))?.label || info.name || ''
    };
  }
  return { ok: true, snapshot: snapText, refs: enhancedRefs, enhanced: true, enhancedCount: enhancedInfo.length };
}
```

### 已知限制
- enhancedCount 只是增强标签数，不代表最终snapshot中的节点数
- 分页策略在抖店页面可能无效（抖店列表页没有清晰的heading/landmark结构）

---

## Step2: 自动重试机制

### 方案状态
**🔄 架构调整，不按原方案实施**

### 原方案问题
Python Bridge层封装自动重试，存在3个🔴严重漏洞：

1. **危险fallback**：无相似匹配时选第一个同role元素 → 可能误操作危险按钮
2. **非幂等操作双重执行**：click可能已成功但返回失败，重试导致重复提交
3. **并发竞态**：`_last_snapshot`共享状态，多任务并发时互相覆盖

### 修正方案
- Node.js Bridge层：返回结构化错误码（如`ELEMENT_NOT_FOUND`, `STALE_ELEMENT`, `NETWORK_TIMEOUT`）
- Agent层决策：收到错误码后，根据业务上下文决定是否重试、如何重试
- 不在Bridge层自动模糊匹配ref

---

## Step3: 操作录制回放

### 方案状态
**🔄 降级为简单场景**

### 原方案问题
1. **敏感数据泄露**：beforeSnapshot/afterSnapshot包含完整HTML，含CSRF Token、Cookie等
2. **ref重映射高风险**：Jaccard算法对中文不友好，可能选错按钮
3. **不适合抖店复杂业务**：页面动态性高，重放几乎必然失败

### 修正方案
- 仅用于简单场景：登录流程、表单填表
- 复杂业务场景（批量上下架等）→ Agent驱动
- 录制数据必须脱敏后才能存储

---

## Step4: 多标签页管理

### 方案状态
**🔄 架构重构，不按方案C实施**

### 原方案问题（方案C）
- CDP连接和Playwright新标签页属于不同BrowserContext，登录态不共享
- 混合架构中CDP session管理复杂，容易状态混乱
- 多线程共享`_current` → 并发竞态

### 修正方案
**每店铺独立BrowserClaw实例**：
- 每个店铺标签页 → 独立BrowserClaw实例
- 独立CDP连接
- 登录态通过手动首次登录+storageState注入
- 并发控制：每个实例独立运行，不共享状态

---

## Step5: 抖店业务深度自动化

### 方案状态
**🔄 分期解决，优先安全加固**

### 发现的8个🔴关键漏洞

| # | 漏洞 | 影响 |
|---|------|------|
| 1 | CDP URL明文+无认证 | 远程浏览器劫持 |
| 2 | 跨店会话隔离不足 | 订单/消息串位 |
| 3 | 批量操作无安全确认 | 误下架爆款/误上架违规商品 |
| 4 | 无验证码处理 | 触发风控→封店 |
| 5 | 无登录态过期检测 | 持续无效操作→风控雪崩 |
| 6 | Node.js Bridge无认证 | 内网横向渗透 |
| 7 | 无速率限制 | IP/账号被封 |
| 8 | 凭证明文存储 | 店铺被直接接管 |

### 优先级排序
1. **P0**: 验证码处理（否则所有自动化无法跑起来）
2. **P0**: 登录态检测+自动重新登录
3. **P1**: CDP安全加固（认证+加密）
4. **P1**: 批量操作二次确认
5. **P2**: 速率限制+行为仿真
6. **P3**: 审计日志+数据持久化

---

## 关键发现：BrowserClaw `_snapshotForAI` trim Bug

**所有增强方案失败的根本原因**：

BrowserClaw的`_snapshotForAI`内部调用`opts.fn.trim()`，当调用`page.snapshot()`或`page.ariaSnapshot()`前通过`page.evaluate()`注入`aria-label`：

```javascript
// 这段代码会触发 opts.fn.trim is not a function
await page.evaluate(() => { el.setAttribute('aria-label', 'xxx'); });
const snap = await page.snapshot(); // 💥 崩溃
```

**实测影响**：
- 抖店登录页：enhancedSnapshot → `opts.fn.trim is not a function`
- ariaSnapshot直接调用 → 同样错误
- 降级到普通snapshot → 成功但无增强

**最终方案**：不做DOM修改，改为JS从DOM提取信息后与snapshot结果在Node.js层合并。

---

## 架构决策汇总

| 决策点 | 原方案 | 修正后 |
|--------|--------|--------|
| 增强策略 | DOM修改+ariaSnapshot | JS DOM分析+标准snapshot合并 |
| 自动重试 | Python层封装 | Node.js错误码+Agent决策 |
| 录制回放 | 通用录制系统 | 降级为简单填表场景 |
| 多标签页 | 方案C混合架构 | 每店铺独立实例 |
| 业务自动化 | 直接全量实施 | 分期，验证码+登录态P0优先 |

---

## 下一步行动

### 立即可做
1. 验证Step1的enhancedSnapshot在抖店登录页是否正常输出增强标签
2. 统一`BrowserClawBridge.launch()` API（移除不存在的`user_data_dir`参数）

### 短期（1-2周）
1. Node.js Bridge层：增加结构化错误码返回
2. 实现验证码检测+暂停机制
3. 实现登录态探针+自动重新登录

### 中期（1个月）
1. 每店铺独立BrowserClaw实例架构
2. 批量操作"预校验-执行-校验"原子化
3. 速率限制+随机延迟框架
