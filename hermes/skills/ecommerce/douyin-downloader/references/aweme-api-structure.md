# 抖音 aweme_detail API 响应结构

## video 字段完整key列表

```
audio, big_thumbs, bit_rate, bit_rate_audio, cdn_url_expired,
cover, cover_original_scale, download_addr, download_suffix_logo_addr,
duration, dynamic_cover, format, gaussian_cover,
has_download_suffix_logo_addr, has_watermark, height, is_h265,
is_long_video, is_source_HDR, meta, origin_cover, play_addr,
play_addr_265, play_addr_h264, ratio, video_model, width
```

## download_addr vs play_addr

两者uri相同，但内容不同：
- `download_addr` — 有音轨的完整视频，3个URL
- `play_addr` — 纯画面流（无音轨），3个URL

## bit_rate 列表结构

每个bit_rate项包含：
- `bit_rate`: 码率数值
- `gear_name`: 如 normal_720_0, low_720_0, low_540_0, adapt_low_540_0, adapt_lowest_720_1, adapt_540_1
- `quality_type`: 质量等级
- `play_addr`: 有url_list（无音轨）
- `download_addr`: **全部为None**（只有顶层video.download_addr有值）

示例（11个码率档位）：
```
[0] bit_rate=745536, gear=normal_720_0, quality=10
[1] bit_rate=659985, gear=low_720_0, quality=211
[2] bit_rate=609655, gear=low_540_0, quality=292
[3] bit_rate=420703, gear=adapt_low_540_0, quality=291
[4] bit_rate=322189, gear=adapt_lowest_720_1, quality=15
[5] bit_rate=290808, gear=adapt_540_1, quality=28
[6] bit_rate=605642, gear=low_720_0, quality=211  (H265)
[7] bit_rate=555313, gear=low_540_0, quality=292  (H265)
...
```

## aweme/post API（批量下载）

URL: `https://www.douyin.com/aweme/v1/web/aweme/post/`
参数: `sec_user_id`, `max_cursor`, `count`, `aid`, `version_code` 等
**不需要a_bogus签名**，Cookie + session.get即可

## aweme/detail API（单链接下载）

URL: `https://www.douyin.com/aweme/v1/web/aweme/detail/`
参数: `aweme_id`, `device_platform=webapp`, `aid=6383`, `version_code=170400`
**必须带a_bogus签名**，否则返回空body

## 短链接重定向链

`https://v.douyin.com/xxx/` → 302 → 可能多跳 → 最终：
- `https://www.douyin.com/video/{aweme_id}`
- `https://www.douyin.com/discovery?modal_id={aweme_id}`
