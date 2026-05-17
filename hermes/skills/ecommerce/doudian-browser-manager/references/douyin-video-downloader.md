# 抖音视频下载器关键技术

## aweme/detail API需要a_bogus签名

`aweme/v1/web/aweme/detail/` 这个API调用**必须携带a_bogus参数**，否则返回空body。
对比：
- `aweme/v1/web/aweme/post/` — 获取用户作品列表，**不需要签名**，直接Cookie即可
- `aweme/v1/web/aweme/detail/` — 获取单个视频详情，**需要a_bogus签名**

没有签名时API返回 `status=200, content-length=0`（空body）。

## a_bogus签名算法

来自 [Evil0ctal/Douyin_TikTok_Download_API](https://github.com/Evil0ctal/Douyin_TikTok_Download_API) (Apache 2.0)
文件：`crawlers/douyin/web/abogus.py`（635行）

**依赖**：`pip install gmssl`

**算法原理**：SM3哈希（两次）+ RC4加密（key="y"）+ 自定义Base64编码

**使用方式**：
```python
from urllib.parse import urlencode, quote
import sys
sys.path.insert(0, r'D:\SimonApp\douyin-downloader')
from abogus import ABogus

bogus = ABogus()
params = {
    'aweme_id': '7632770343203847355',
    'device_platform': 'webapp',
    'aid': '6383',
    'version_code': '170400',
}
params_str = urlencode(params)
a_bogus = quote(bogus.get_value(params_str), safe='')
api_url = f'https://www.douyin.com/aweme/v1/web/aweme/detail/?{params_str}&a_bogus={a_bogus}'
```

**文件位置**：Windows 3号节点 `D:\SimonApp\douyin-downloader\abogus.py`
**本地备份**：`/tmp/douyin-downloader/abogus.py`

## Cookie格式

浏览器插件（如Tabbit/Cookie Editor）导出的JSON数组格式：
```json
[{"name":"sessionid","value":"xxx","domain":".douyin.com","path":"/",...}]
```
需要转换为 `name=value; name=value` 格式：
```python
cookie_str = '; '.join(f"{c['name']}={c['value']}" for c in cookies_json if c['name'])
```

关键Cookie字段（必须有）：
- `sessionid` / `sessionid_ss` — 登录态
- `sid_guard` — 防止session劫持
- `ttwid` — 设备标识
- `msToken` — 请求令牌（越长越好，通常60+字符）
- `__ac_nonce` / `__ac_signature` — 签名相关

## 短链接解析

`v.douyin.com/xxx` 重定向后URL格式为 `https://www.douyin.com/discovery?modal_id=XXX`
不是 `/video/XXX` 格式，所以正则要包含 `modal_id=(\d+)`。

分享文本格式示例：
```
4.12 06/07 MJi:/ a@a.nQ 一口气看完... https://v.douyin.com/JswbFRVKv64/ 复制此链接，打开Dou音搜索
```
处理步骤：
1. 先用正则提取所有URL
2. 跟随重定向获取最终URL
3. 从最终URL或页面HTML中提取视频ID

## 部署记录（3号节点）

- 下载器目录：`D:\SimonApp\douyin-downloader\`
- 主程序：`douyin_downloader_main.py`（168KB+，含a_bogus集成）
- 签名模块：`abogus.py`
- Cookie配置：`config.ini`
- 启动器：`启动.pyw`（无黑框）
- 桌面快捷方式：`抖音下载器.lnk`
