# 小猪管理器授权流程 — 会话验证记录

## 授权页
- URL: `https://fuwu.jinritemai.com/authorize?service_id=21236&loginType=1`
- 标题: 服务市场-授权

## 授权步骤（已验证 2026-05-07）
1. 确保已登录抖店后台（企业选择→抖店工作台）
2. 导航到授权页URL
3. **勾选协议checkbox**: `input.auxo-checkbox-input` — 不勾选则确认按钮点击无效
4. **点击确认授权**: `button.okButton--as2q6`
5. 跳转到: `https://xiaozhu.huanhou.cn/c?checkExpire=true`

## 小猪管理器页面结构
- AUTH_STATUS: hidden input, 值为负数（如-25269438）
- 授权到期日: 2027-01-15
- 顶部导航: 12个店铺快速切换, 格式 `/c/duo-dian-login?shopId=XXXX`
- 左侧菜单: 商品搬家/抓搬/同步/刷新/云控/1688搬家/库存修改/店铺管家/批量操作等
- detailFrame iframe: 1300x800, src指向小猪自身URL

## 12个店铺shopId映射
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
| 12 | 更多(需升级) | — |

## 关键功能URL
- 商品搬家: `/c/shopCopy/newShoplist`
- 抓搬: `/c/shopCopy/localItemList/{shopId}?count=10`
- 商品同步: `/c/shopCopy/tongbu/{shopId}?count=10`
- 商品刷新: `/c/shopCopy/refreshItemList/{shopId}?count=10`
- 商品云控: `/c/batchCreateYunKu/kulist`
- 1688搬家: `/c/open1688CopyItem/itemList`
- 库存修改: `/c/batchStock/quickForm`
- 店铺管家: `/c/duodianTrust/list`
- 批量删除/下架/修改: `/c/combainSearch/index`
- 违规自动删除: `/c/batchDelItem/manage?miniType=2`

## 登录页邮箱切换（关键陷阱）
- 默认模式: 手机验证码登录（input type=number, placeholder=手机号码）
- 邮箱切换按钮: `class='account-center-switch-button switch-switch false email'`
- 不是"邮箱登录"tab文字！那个"其他登录方式"是扫码登录
- 切换后: input type=text placeholder=请输入邮箱 + input type=password

## Windows远程启动GUI程序
- SSH `cmd /c start` → Session 0，GUI不可见，Edge启动后CDP可用但窗口不显示
- schtasks /IT → 有时也不行
- **可靠方案**: PowerShell `Invoke-WmiMethod -Path Win32_Process -Name Create -ArgumentList 'cmd'`
  - 返回PID，进程在Console会话(Session 1)运行
  - Edge窗口可见（如果RDP连接着）
- CDP端口9224只监听127.0.0.1，从1号Linux必须SSH隧道或SSH内部curl

## Windows Python GBK编码问题
- Python print中文到stdout/stderr → UnicodeEncodeError (gbk codec)
- subprocess.run(text=True)读取含中文的stdout → 同样GBK错误
- 修复:
  1. safe_print: try/except UnicodeEncodeError → encode('ascii','replace')
  2. subprocess: 用 capture_output=True (bytes) + decode('utf-8', errors='replace')
  3. 写日志文件时指定 encoding='utf-8'
