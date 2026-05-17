# CDP登录 + 小猪授权 完整流程记录

## 会话: 20260507_012803_196d41

### 环境条件
- 3号节点 192.168.0.107, Win10, Edge浏览器
- CDP端口 9224, shop_02 User Data目录
- 账号: sundoudian10@163.com / Yxh6557259

### 踩坑历程

#### 1. Edge启动问题
- `cmd /c start msedge ...` 从SSH执行 → Edge进程启动但在Session 0，窗口不可见
- `schtasks /Create /SC ONCE /IT` → 也不可靠，时间计算麻烦
- **最终方案**: WMI `Invoke-WmiMethod -Path Win32_Process -Name Create`
  ```python
  subprocess.run(["powershell", "-Command",
    f"$proc = Invoke-WmiMethod -Path Win32_Process -Name Create -ArgumentList '{cmd}'; $proc.ProcessId"],
    capture_output=True, text=True, timeout=15)
  ```

#### 2. 登录页邮箱模式切换
- 登录页默认是**手机验证码模式**，不是邮箱模式
- "其他登录方式"按钮 → 扫码登录等，不是邮箱登录
- **邮箱登录的真正切换按钮**: `class='account-center-switch-button switch-switch false email'`
- 这个按钮在页面右侧，看起来像个toggle switch

#### 3. 登录按钮disabled问题
- 即使填了邮箱密码，登录按钮仍disabled
- 原因1: 协议checkbox没勾选 → `input[type="checkbox"]` 必须checked
- 原因2: 表单验证失败 → 需要用dispatchEvent触发React状态更新
- **evaluate填写比Playwright fill更可靠**:
  ```python
  await page.evaluate(f"""() => {{
      const inputs = document.querySelectorAll('input');
      for (const inp of inputs) {{
          if (inp.placeholder && inp.placeholder.includes('邮箱')) {{
              inp.focus(); inp.value = '{EMAIL}';
              inp.dispatchEvent(new Event('input', {{bubbles: true}}));
              inp.dispatchEvent(new Event('change', {{bubbles: true}}));
          }}
      }}
  }}""")
  ```

#### 4. 小猪管理器授权
- 授权页URL: `https://fuwu.jinritemai.com/authorize?service_id=21236&loginType=1`
- **必须先勾选协议checkbox**: `input.auxo-checkbox-input`
- 然后点击: `button.okButton--as2q6`
- 授权后跳转: `https://xiaozhu.huanhou.cn/c?checkExpire=true`

#### 5. 小猪管理器页面结构
- 顶部导航: 12个店铺快速切换，链接格式 `/c/duo-dian-login?shopId=XXXX`
- 左侧菜单: 商品搬家/抓搬/同步/刷新/云控/1688搬家/库存修改/店铺管家等
- 主内容区在 `iframe#detailFrame` (1300x800)
- AUTH_STATUS: hidden input, 值为负数
- 授权到期: 2027-01-15

#### 6. Windows GBK编码
- Python print中文 → UnicodeEncodeError: 'gbk' codec
- subprocess text=True → GBK解码失败
- **解法**: 
  - 用 `safe_print()` 包装
  - subprocess用 `capture_output=True` (bytes) + `decode('utf-8', errors='replace')`

### 12店铺shopId映射
| # | 店铺名 | shopId |
|---|--------|--------|
| 1 | 江西乐群云家居有限公司专卖店 | 188218891 |
| 2 | 江西乐群家居旗舰店 | 272229118 |
| 3 | 江西乐群业家居旗舰店 | 259936672 |
| 4 | 福建诚发电子商务有限公司专卖店 | 241226187 |
| 5 | 江西志诚发家居专卖店 | 241927354 |
| 6 | 乐群家居旗舰店 | 259982822 |
| 7 | 元乐群云家居专卖店 | 233924096 |
| 8 | 江西乐群云家居有限公司368专卖店 | 229615864 |
| 9 | 江西乐诚发家居专卖店 | 229607299 |
| 10 | 乐群商贸店 | 216391341 |
| 11 | CAIDAY KESHY商贸家居专卖店 | 16117273 |

### 关键结论
- **12个店铺全在小猪管理器里**，1个账号登录即可操作所有店
- 但每个店的抖店后台仍需单独登录（登出再登下一个）
- Cookie有效期约3天，需<=48小时保活
- doudian_manager.py v1.0 已部署到3号节点
