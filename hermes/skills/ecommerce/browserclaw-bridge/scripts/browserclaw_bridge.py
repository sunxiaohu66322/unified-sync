"""
BrowserClaw Python Bridge v2.1 - 长驻进程模式
新增: click_at_xy (坐标点击穿透iframe), fill_input (React受控组件), 
      vision_click (截图+Vision AI+坐标点击降级链), page_info, 
      wait_for_network_idle, wait_for_element, screenshot_to_file

用法:
    from browserclaw_bridge import BrowserClawBridge
    
    bc = BrowserClawBridge()
    bc.launch(headless=False, stealth=True)
    bc.navigate('https://fxg.jinritemai.com/login/common', wait_ms=5000)
    
    # Snapshot - 核心功能
    snap = bc.snapshot()
    print(snap['snapshot'])  # 精简 accessibility tree 文本
    print(snap['refs'])      # ref → {role, name} 映射
    
    # 点击 - 通过 ref
    ref, line = bc.find_ref_by_text('邮箱登录')
    bc.click(ref, wait_ms=1000)
    
    # ⚠️ 页面变化后必须重新 snapshot！ref 会失效！
    snap = bc.snapshot()
    
    # 输入
    bc.type_text('e22', 'sundoudian10@163.com')
    
    # === v2.1 新增 ===
    
    # 坐标点击（穿透iframe/shadow DOM）
    bc.click_at_xy(400, 300)
    
    # React受控组件填充
    bc.fill_input('input[name="email"]', 'user@example.com')
    
    # 截图+Vision AI+坐标点击降级链
    bc.vision_click('邮箱登录按钮')
    
    # 拖拽（滑块验证码）
    bc.drag(200, 400, 350, 400, steps=15)
    
    # 页面信息
    info = bc.page_info()
    
    # 等待网络空闲
    bc.wait_for_network_idle()
    
    # 截图保存到文件
    bc.screenshot_to_file('/tmp/page.png')
    
    # 关闭
    bc.exit()
"""
import subprocess
import json
import os
import sys
import time


class BrowserClawBridge:
    """BrowserClaw Python 封装，通过 stdin/stdout 与 Node.js bridge 通信"""

    # 默认 bridge 路径（3号节点）
    DEFAULT_BRIDGE_JS = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'browserclaw_bridge2.js'
    )

    def __init__(self, bridge_js=None):
        self.bridge_js = bridge_js or self.DEFAULT_BRIDGE_JS
        self.proc = None
        self._last_snapshot = None

    def _ensure_running(self):
        """确保 Node.js bridge 进程在运行"""
        if self.proc is None or self.proc.poll() is not None:
            env = dict(os.environ)
            env["NODE_PATH"] = env.get("NODE_PATH", "") + ":/home/simon/.npm-global/lib/node_modules"
            self.proc = subprocess.Popen(
                ["node", self.bridge_js],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                bufsize=0,
                env=env,
            )
            # 读取初始化信号
            line = self.proc.stdout.readline().decode('utf-8').strip()
            if not line:
                raise RuntimeError("Bridge failed to start")
            init = json.loads(line)
            if not init.get('ok'):
                raise RuntimeError("Bridge failed: " + str(init))

    def _call(self, action, **kwargs):
        """发送命令到 Node.js bridge，返回结果"""
        self._ensure_running()
        cmd = json.dumps({'action': action, **kwargs}, ensure_ascii=False)
        self.proc.stdin.write((cmd + '\n').encode('utf-8'))
        self.proc.stdin.flush()

        line = self.proc.stdout.readline().decode('utf-8').strip()
        if not line:
            raise RuntimeError("Bridge returned empty response")
        return json.loads(line)

    def launch(self, headless=False, stealth=True):
        """启动新浏览器"""
        r = self._call('launch', headless=headless, stealth=stealth)
        if not r.get('ok'):
            raise RuntimeError(f"Launch failed: {r.get('error')}")
        return r

    def connect(self, cdp_url='http://127.0.0.1:9224', stealth=True):
        """连接已有 CDP 浏览器"""
        r = self._call('connect', cdpUrl=cdp_url, stealth=stealth)
        if not r.get('ok'):
            raise RuntimeError(f"Connect failed: {r.get('error')}")
        return r

    def navigate(self, url, wait_ms=3000):
        """导航到 URL"""
        r = self._call('navigate', url=url, waitMs=wait_ms)
        if not r.get('ok'):
            raise RuntimeError(f"Navigate failed: {r.get('error')}")
        return r

    def snapshot(self, timeout=30000):
        """获取 accessibility tree snapshot"""
        r = self._call('snapshot', timeout=timeout)
        if r.get('ok'):
            self._last_snapshot = r
        return r

    def click(self, ref, wait_ms=0):
        """点击元素（通过 ref）"""
        r = self._call('click', ref=ref, waitMs=wait_ms)
        if not r.get('ok'):
            raise RuntimeError(f"Click failed: {r.get('error')}")
        return r

    def type_text(self, ref, text, delay=30):
        """在元素中输入文字（先聚焦再键盘输入）"""
        r = self._call('type', ref=ref, text=text, delay=delay)
        if not r.get('ok'):
            raise RuntimeError(f"Type failed: {r.get('error')}")
        return r

    def fill(self, ref, text):
        """填充元素（fill 失败自动降级到 type）"""
        r = self._call('fill', ref=ref, text=text)
        if not r.get('ok'):
            raise RuntimeError(f"Fill failed: {r.get('error')}")
        return r

    def wait(self, ms=1000):
        """等待指定毫秒"""
        return self._call('wait', ms=ms)

    def url(self):
        """获取当前页面 URL"""
        r = self._call('url')
        return r.get('url') if r.get('ok') else None

    def title(self):
        """获取当前页面标题"""
        r = self._call('title')
        return r.get('title') if r.get('ok') else None

    def screenshot(self, full_page=False):
        """截图（返回 base64）"""
        r = self._call('screenshot', fullPage=full_page)
        return r

    def cookies(self):
        """获取 cookies"""
        r = self._call('cookies')
        return r.get('cookies') if r.get('ok') else None

    def close(self):
        """关闭浏览器（不退出 bridge）"""
        return self._call('close')

    def exit(self):
        """关闭浏览器并退出 bridge"""
        try:
            self._call('exit')
        except:
            pass
        if self.proc:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=5)
            except:
                try:
                    self.proc.kill()
                except:
                    pass
        self.proc = None

    # ============================================================
    # v2.1 新增方法
    # ============================================================

    def click_at_xy(self, x, y, button='left', clicks=1, wait_ms=500):
        """坐标点击（穿透iframe/shadow DOM/cross-origin）
        
        使用 CDP Input.dispatchMouseEvent，在Chrome合成器层派发，
        自动穿透iframe、shadow DOM、跨域限制。
        
        这是当snapshot找不到元素时的最终降级手段。
        
        Args:
            x: X坐标（相对viewport左上角）
            y: Y坐标（相对viewport左上角）
            button: 'left'/'right'/'middle'
            clicks: 点击次数
            wait_ms: 点击后等待毫秒
        """
        r = self._call('click_at_xy', x=x, y=y, button=button, clicks=clicks, waitMs=wait_ms)
        if not r.get('ok'):
            raise RuntimeError(f"click_at_xy failed: {r.get('error')}")
        return r

    def drag(self, start_x, start_y, end_x, end_y, steps=10, hold_ms=200, wait_ms=500):
        """拖拽操作（用于滑块验证码等场景）
        
        模拟人类拖拽：按住→逐步移动（带随机抖动）→释放
        
        Args:
            start_x/start_y: 起始坐标
            end_x/end_y: 终点坐标
            steps: 拖动步数（越多越平滑）
            hold_ms: 按住后等待时间（模拟人类反应）
            wait_ms: 释放后等待时间
        """
        r = self._call('press_and_hold', 
                       startX=start_x, startY=start_y, 
                       endX=end_x, endY=end_y,
                       steps=steps, holdMs=hold_ms, waitMs=wait_ms)
        if not r.get('ok'):
            raise RuntimeError(f"drag failed: {r.get('error')}")
        return r

    def fill_input(self, selector, text, clear_first=True, timeout=5000):
        """React/Vue受控组件填充
        
        标准fill()用Playwright的fill，可能被React/Vue的受控输入拦截。
        fill_input()用以下策略确保框架感知：
        1. 等待元素可见
        2. 点击聚焦
        3. Ctrl+A全选 + Backspace清空
        4. insertText输入（绕过框架keydown监听）
        5. 派发synthetic input+change事件（触发框架状态更新）
        
        Args:
            selector: CSS选择器
            text: 要填入的文本
            clear_first: 是否先清空（默认True）
            timeout: 等待元素超时毫秒
        """
        r = self._call('fill_input', selector=selector, text=text, 
                       clearFirst=clear_first, timeout=timeout)
        if not r.get('ok'):
            raise RuntimeError(f"fill_input failed: {r.get('error')}")
        return r

    def screenshot_to_file(self, path=None, full_page=False):
        """截图保存到文件
        
        Args:
            path: 保存路径（默认 /tmp/bc_screenshot_时间戳.png）
            full_page: 是否全页截图
            
        Returns:
            {'ok': True, 'path': '/tmp/...', 'size': 12345}
        """
        r = self._call('screenshot_to_file', path=path, fullPage=full_page)
        if not r.get('ok'):
            raise RuntimeError(f"screenshot_to_file failed: {r.get('error')}")
        return r

    def page_info(self):
        """获取页面信息（viewport+scroll+页面尺寸）
        
        Returns:
            {'url', 'title', 'w', 'h', 'sx', 'sy', 'pw', 'ph'}
            w/h = viewport宽高, sx/sy = scroll偏移, pw/ph = 页面总宽高
        """
        r = self._call('page_info')
        if not r.get('ok'):
            raise RuntimeError(f"page_info failed: {r.get('error')}")
        return r

    def wait_for_network_idle(self, timeout=10000):
        """等待网络请求空闲
        
        适用于表单提交、SPA路由切换后等待数据加载完成。
        超时不报错（返回timedOut=True）。
        """
        r = self._call('wait_for_network_idle', timeout=timeout)
        return r

    def wait_for_element(self, selector, timeout=10000, visible=False):
        """等待元素出现
        
        Args:
            selector: CSS选择器
            timeout: 超时毫秒
            visible: 是否要求可见（默认只要求存在DOM中）
        """
        r = self._call('wait_for_element', selector=selector, 
                       timeout=timeout, visible=visible)
        if not r.get('ok'):
            raise RuntimeError(f"wait_for_element failed: {r.get('error')}")
        return r

    def vision_click(self, description, wait_ms=1000, max_retries=2):
        """截图→Vision AI识别→坐标点击 降级链
        
        当snapshot找不到元素时的最终降级手段：
        1. 截图保存到文件
        2. 用Vision AI分析截图，找到目标元素的坐标
        3. 用click_at_xy坐标点击
        
        ⚠️ 此方法需要Vision AI工具配合（Hermes的vision_analyze或
           MiniMax的understand_image），不能在Bridge内部直接调用。
           使用方式：先screenshot_to_file，再外部调Vision AI，
           最后click_at_xy。
        
        Args:
            description: 要点击的元素描述（传给Vision AI）
            wait_ms: 点击后等待毫秒
            max_retries: 最大重试次数
            
        Returns:
            {'ok': True, 'path': 截图路径} — 需要外部Vision AI配合
        """
        # 截图
        shot = self.screenshot_to_file()
        return {
            'ok': True, 
            'path': shot['path'],
            'hint': f'截图已保存到 {shot["path"]}，请用Vision AI分析找到"{description}"的坐标，然后调用 click_at_xy(x, y)'
        }

    # === 高级方法 ===

    def find_ref_by_text(self, text, partial=False):
        """在最近 snapshot 中按文本查找 ref
        
        Returns: (ref, line) or (None, None)
        """
        if not self._last_snapshot:
            self.snapshot()
        
        snap_text = self._last_snapshot.get('snapshot', '')
        refs = self._last_snapshot.get('refs', {})
        
        for ref_id, info in refs.items():
            name = info.get('name', '')
            if (partial and text in name) or (not partial and text == name):
                return ref_id, name
        
        # 在 snapshot 文本中搜索
        for line in snap_text.split('\n'):
            if text in line:
                # 提取 ref
                import re
                m = re.search(r'\[ref=(e?\d+)\]', line)
                if m:
                    return m.group(1), line.strip()
        
        return None, None

    def find_refs_by_role(self, role):
        """在最近 snapshot 中按 role 查找所有元素
        
        Returns: [(ref, info), ...]
        """
        if not self._last_snapshot:
            self.snapshot()
        
        refs = self._last_snapshot.get('refs', {})
        return [(ref_id, info) for ref_id, info in refs.items() if info.get('role') == role]

    def get_interactive_elements(self):
        """获取所有交互元素
        
        Returns: [(ref, info), ...]
        """
        if not self._last_snapshot:
            self.snapshot()
        
        refs = self._last_snapshot.get('refs', {})
        interactive_roles = {
            'button', 'link', 'textbox', 'checkbox', 'radio',
            'combobox', 'tab', 'menuitem', 'switch', 'searchbox',
            'slider', 'spinbutton', 'treeitem'
        }
        return [
            (ref_id, info) for ref_id, info in refs.items()
            if info.get('role') in interactive_roles
        ]

    def get_snapshot_for_llm(self):
        """获取给 LLM 看的精简 snapshot（只含交互元素）"""
        if not self._last_snapshot:
            self.snapshot()
        
        elements = self.get_interactive_elements()
        lines = []
        for ref, info in elements:
            role = info.get('role', '')
            name = info.get('name', '')
            lines.append(f"[ref={ref}] {role}: {name}")
        return '\n'.join(lines)

    def batch(self, actions):
        """批量执行操作
        
        actions: [{'action': 'click', 'ref': 'e16'}, ...]
        """
        results = []
        for act in actions:
            action = act.get('action')
            if action == 'click':
                r = self.click(act['ref'], wait_ms=act.get('waitMs', 0))
            elif action == 'type':
                r = self.type_text(act['ref'], act['text'], delay=act.get('delay', 30))
            elif action == 'fill':
                r = self.fill(act['ref'], act['text'])
            elif action == 'fill_input':
                r = self.fill_input(act['selector'], act['text'])
            elif action == 'click_at_xy':
                r = self.click_at_xy(act['x'], act['y'], wait_ms=act.get('waitMs', 500))
            elif action == 'wait':
                r = self.wait(act.get('ms', 1000))
            elif action == 'snapshot':
                r = self.snapshot()
            else:
                r = {'ok': False, 'error': f'Unknown action: {action}'}
            results.append(r)
        return results

    def __del__(self):
        try:
            self.exit()
        except:
            pass
