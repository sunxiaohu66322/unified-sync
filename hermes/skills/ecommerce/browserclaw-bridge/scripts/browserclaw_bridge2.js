/**
 * BrowserClaw Bridge v2.1 - 长驻进程模式
 * 新增: click_at_xy (坐标点击穿透iframe), fill_input (React受控组件), screenshot_to_file
 * 
 * Python 通过 stdin 发送 JSON 指令，Node.js 通过 stdout 返回 JSON 结果
 * 
 * 通信协议:
 *   Python → Node: JSON + \n  (一行一个命令)
 *   Node → Python: JSON + \n  (一行一个结果)
 *   特殊命令: {"action":"exit"} 关闭浏览器并退出
 */
const bc = require('browserclaw');
const readline = require('readline');
const fs = require('fs');
const path = require('path');

let browser = null;
let page = null;

/**
 * 获取 Playwright Page 对象（内部辅助）
 */
async function getPwPage() {
  if (!page) throw new Error('No page');
  return await page.playwrightPage();
}

/**
 * 获取 CDP Session（内部辅助，用于底层操作）
 */
async function getCdpSession() {
  const pwPage = await getPwPage();
  return await pwPage.context().newCDPSession(pwPage);
}

async function handleCommand(cmd) {
  const { action, ...args } = cmd;

  switch (action) {
    case 'launch': {
      if (browser) { try { await browser.stop(); } catch(e) {} }
      browser = await bc.BrowserClaw.launch({
        headless: args.headless !== false,
        stealth: args.stealth !== false,
        allowInternal: true,
      });
      page = null;
      return { ok: true, msg: 'Browser launched' };
    }

    case 'connect': {
      if (browser) { try { await browser.stop(); } catch(e) {} }
      // BrowserClaw.connect takes a URL string, not an object
      const cdpUrl = typeof args.cdpUrl === 'string' ? args.cdpUrl : (args.cdpUrl && args.cdpUrl.cdpUrl) || 'http://127.0.0.1:9224';
      const stealth = args.stealth !== false;
      const connOpts = stealth ? {} : { stealth: false };
      browser = await bc.BrowserClaw.connect(cdpUrl, connOpts);
      page = null;
      return { ok: true, msg: 'Connected to CDP: ' + cdpUrl };
    }

    case 'navigate': {
      if (!browser) return { ok: false, error: 'No browser' };
      await browser.open(args.url);
      page = await browser.currentPage();
      if (args.waitMs) await new Promise(r => setTimeout(r, args.waitMs));
      return { ok: true, url: await page.url() };
    }

    case 'snapshot': {
      if (!browser) return { ok: false, error: 'No browser' };
      if (!page) page = await browser.currentPage();
      try {
        const snap = await page.snapshot({ timeout: args.timeout || 30000 });
        const snapObj = typeof snap === 'string' ? JSON.parse(snap) : snap;
        return { ok: true, snapshot: snapObj.snapshot, refs: snapObj.refs, stats: snapObj.stats };
      } catch(e) {
        return { ok: false, error: e.message };
      }
    }

    case 'click': {
      if (!page) page = await browser.currentPage();
      if (!page) return { ok: false, error: 'No page' };
      try {
        await page.click(args.ref);
        if (args.waitMs) await new Promise(r => setTimeout(r, args.waitMs));
        return { ok: true, clicked: args.ref };
      } catch(e) {
        return { ok: false, error: e.message, ref: args.ref };
      }
    }

    // === 新增: 坐标点击（穿透iframe/shadow DOM） ===
    case 'click_at_xy': {
      if (!page) page = await browser.currentPage();
      if (!page) return { ok: false, error: 'No page' };
      try {
        const x = args.x;
        const y = args.y;
        const button = args.button || 'left';
        const clicks = args.clicks || 1;
        
        const pwPage = await getPwPage();
        const cdp = await pwPage.context().newCDPSession(pwPage);
        
        for (let i = 0; i < clicks; i++) {
          // mousePressed
          await cdp.send('Input.dispatchMouseEvent', {
            type: 'mousePressed',
            x, y,
            button,
            clickCount: clicks,
            buttons: button === 'left' ? 1 : button === 'right' ? 2 : 4
          });
          // mouseReleased
          await cdp.send('Input.dispatchMouseEvent', {
            type: 'mouseReleased',
            x, y,
            button,
            clickCount: clicks,
            buttons: 0
          });
        }
        
        if (args.waitMs) await new Promise(r => setTimeout(r, args.waitMs));
        return { ok: true, x, y, button, clicks };
      } catch(e) {
        return { ok: false, error: e.message, x: args.x, y: args.y };
      }
    }

    // === 新增: 按住拖拽（用于滑块验证码） ===
    case 'press_and_hold': {
      if (!page) page = await browser.currentPage();
      if (!page) return { ok: false, error: 'No page' };
      try {
        const { startX, startY, endX, endY, steps, holdMs } = args;
        const pwPage = await getPwPage();
        const cdp = await pwPage.context().newCDPSession(pwPage);
        
        // mousePressed
        await cdp.send('Input.dispatchMouseEvent', {
          type: 'mousePressed',
          x: startX, y: startY,
          button: 'left',
          clickCount: 1,
          buttons: 1
        });
        
        // 等一下再拖（模拟人类行为）
        await new Promise(r => setTimeout(r, holdMs || 200));
        
        // 逐步拖动
        const actualSteps = steps || 10;
        for (let i = 1; i <= actualSteps; i++) {
          const progress = i / actualSteps;
          // 加点随机抖动模拟人类
          const jitterX = (Math.random() - 0.5) * 2;
          const jitterY = (Math.random() - 0.5) * 2;
          const curX = Math.round(startX + (endX - startX) * progress + jitterX);
          const curY = Math.round(startY + (endY - startY) * progress + jitterY);
          
          await cdp.send('Input.dispatchMouseEvent', {
            type: 'mouseMoved',
            x: curX, y: curY,
            button: 'left',
            buttons: 1
          });
          await new Promise(r => setTimeout(r, 15 + Math.random() * 10));
        }
        
        // mouseReleased
        await cdp.send('Input.dispatchMouseEvent', {
          type: 'mouseReleased',
          x: endX, y: endY,
          button: 'left',
          clickCount: 1,
          buttons: 0
        });
        
        if (args.waitMs) await new Promise(r => setTimeout(r, args.waitMs));
        return { ok: true, startX, startY, endX, endY, steps: actualSteps };
      } catch(e) {
        return { ok: false, error: e.message };
      }
    }

    case 'type': {
      if (!page) page = await browser.currentPage();
      if (!page) return { ok: false, error: 'No page' };
      try {
        await page.click(args.ref);
        await new Promise(r => setTimeout(r, 200));
        const pwPage = await page.playwrightPage();
        await pwPage.keyboard.type(args.text, { delay: args.delay || 30 });
        return { ok: true, typed: args.text, ref: args.ref };
      } catch(e) {
        return { ok: false, error: e.message, ref: args.ref };
      }
    }

    case 'fill': {
      if (!page) page = await browser.currentPage();
      if (!page) return { ok: false, error: 'No page' };
      try {
        await page.fill(args.ref, args.text);
        return { ok: true, filled: args.text, ref: args.ref };
      } catch(e) {
        try {
          await page.click(args.ref);
          await new Promise(r => setTimeout(r, 200));
          const pwPage = await page.playwrightPage();
          await pwPage.keyboard.type(args.text, { delay: 30 });
          return { ok: true, filled: args.text, ref: args.ref, fallback: 'type' };
        } catch(e2) {
          return { ok: false, error: e2.message, ref: args.ref };
        }
      }
    }

    // === 新增: React受控组件填充 ===
    case 'fill_input': {
      if (!page) page = await browser.currentPage();
      if (!page) return { ok: false, error: 'No page' };
      try {
        const pwPage = await getPwPage();
        const selector = args.selector;
        const text = args.text;
        const clearFirst = args.clearFirst !== false;
        const timeout = args.timeout || 5000;
        
        // 等待元素出现
        const locator = pwPage.locator(selector);
        await locator.waitFor({ timeout, state: 'visible' });
        
        // 点击聚焦
        await locator.click();
        await new Promise(r => setTimeout(r, 100));
        
        // 全选清空（Ctrl+A / Cmd+A）
        if (clearFirst) {
          const isMac = process.platform === 'darwin';
          await pwPage.keyboard.press(isMac ? 'Meta+a' : 'Control+a');
          await new Promise(r => setTimeout(r, 50));
          await pwPage.keyboard.press('Backspace');
          await new Promise(r => setTimeout(r, 50));
        }
        
        // 用 insertText 输入（绕过框架事件监听）
        await pwPage.keyboard.insertText(text);
        await new Promise(r => setTimeout(r, 50));
        
        // 派发 synthetic input + change 事件（触发React/Vue受控更新）
        await pwPage.evaluate(({ sel, val }) => {
          const el = document.querySelector(sel);
          if (el) {
            // 设置原生值（防止React覆盖）
            const nativeInputValueSetter = Object.getOwnPropertyDescriptor(
              window.HTMLInputElement.prototype, 'value'
            )?.set || Object.getOwnPropertyDescriptor(
              window.HTMLTextAreaElement.prototype, 'value'
            )?.set;
            if (nativeInputValueSetter) {
              nativeInputValueSetter.call(el, val);
            } else {
              el.value = val;
            }
            el.dispatchEvent(new Event('input', { bubbles: true }));
            el.dispatchEvent(new Event('change', { bubbles: true }));
          }
        }, { sel: selector, val: text });
        
        return { ok: true, selector, text, method: 'fill_input' };
      } catch(e) {
        return { ok: false, error: e.message, selector: args.selector };
      }
    }

    case 'wait': {
      await new Promise(r => setTimeout(r, args.ms || 1000));
      return { ok: true, waited: args.ms || 1000 };
    }

    case 'url': {
      if (!page) return { ok: false, error: 'No page' };
      return { ok: true, url: await page.url() };
    }

    case 'title': {
      if (!page) return { ok: true, title: '' };
      return { ok: true, title: await page.title() };
    }

    case 'screenshot': {
      if (!page) page = await browser.currentPage();
      if (!page) return { ok: false, error: 'No page' };
      try {
        const buf = await page.screenshot({ fullPage: args.fullPage });
        const base64 = buf.toString('base64');
        return { ok: true, screenshot_b64: base64, length: base64.length };
      } catch(e) {
        return { ok: false, error: e.message };
      }
    }

    // === 新增: 截图保存到文件 ===
    case 'screenshot_to_file': {
      if (!page) page = await browser.currentPage();
      if (!page) return { ok: false, error: 'No page' };
      try {
        const filePath = args.path || `/tmp/bc_screenshot_${Date.now()}.png`;
        const buf = await page.screenshot({ 
          fullPage: args.fullPage || false,
          type: 'png'
        });
        fs.writeFileSync(filePath, buf);
        return { ok: true, path: filePath, size: buf.length };
      } catch(e) {
        return { ok: false, error: e.message };
      }
    }

    // === 新增: 获取页面信息（viewport+scroll+页面尺寸） ===
    case 'page_info': {
      if (!page) return { ok: false, error: 'No page' };
      try {
        const pwPage = await getPwPage();
        const info = await pwPage.evaluate(() => ({
          url: location.href,
          title: document.title,
          w: window.innerWidth,
          h: window.innerHeight,
          sx: window.scrollX,
          sy: window.scrollY,
          pw: document.documentElement.scrollWidth,
          ph: document.documentElement.scrollHeight
        }));
        return { ok: true, ...info };
      } catch(e) {
        return { ok: false, error: e.message };
      }
    }

    // === 新增: 等待网络空闲 ===
    case 'wait_for_network_idle': {
      if (!page) page = await browser.currentPage();
      if (!page) return { ok: false, error: 'No page' };
      try {
        const pwPage = await getPwPage();
        await pwPage.waitForLoadState('networkidle', { timeout: args.timeout || 10000 });
        return { ok: true };
      } catch(e) {
        // 超时不算致命
        return { ok: true, timedOut: true };
      }
    }

    // === 新增: 等待元素出现 ===
    case 'wait_for_element': {
      if (!page) page = await browser.currentPage();
      if (!page) return { ok: false, error: 'No page' };
      try {
        const pwPage = await getPwPage();
        await pwPage.waitForSelector(args.selector, { 
          timeout: args.timeout || 10000,
          state: args.visible ? 'visible' : 'attached'
        });
        return { ok: true, selector: args.selector };
      } catch(e) {
        return { ok: false, error: e.message, selector: args.selector };
      }
    }

    case 'cookies': {
      if (!page) page = await browser.currentPage();
      if (!page) return { ok: false, error: 'No page' };
      try {
        const cookies = await page.cookies();
        return { ok: true, cookies };
      } catch(e) {
        return { ok: false, error: e.message };
      }
    }

    case 'close': {
      if (browser) {
        try { await browser.stop(); } catch(e) {}
        browser = null;
        page = null;
      }
      return { ok: true, msg: 'Browser closed' };
    }

    case 'exit': {
      if (browser) {
        try { await browser.stop(); } catch(e) {}
      }
      return { ok: true, msg: 'Exiting' };
    }

    default:
      return { ok: false, error: `Unknown action: ${action}` };
  }
}

const rl = readline.createInterface({ input: process.stdin, output: process.stdout, terminal: false });

rl.on('line', async (line) => {
  if (!line.trim()) return;
  try {
    const cmd = JSON.parse(line);
    const result = await handleCommand(cmd);
    process.stdout.write(JSON.stringify(result) + '\n');
    if (cmd.action === 'exit') process.exit(0);
  } catch(e) {
    process.stdout.write(JSON.stringify({ ok: false, error: e.message }) + '\n');
  }
});

process.stdout.write(JSON.stringify({ ok: true, msg: 'Bridge v2.1 ready' }) + '\n');
