# 抖店学习中心API端点与爬取会话记录

## 会话日期：2026-05-08

## API端点完整列表

### 菜单/分类API
| 端点 | 参数 | 返回 | 认证 |
|------|------|------|------|
| `/api/eschool/v2/library/menu/list` | `node_id`, `graphId=312` | 菜单树（含子分类node_id） | Cookie |
| `/api/eschool/v1/function/guide` | `version=1` | 功能引导 | Cookie |

### 文章列表API
| 端点 | 参数 | 返回 | 认证 |
|------|------|------|------|
| `/api/eschool/v2/library/article/list` | `node_id`, `page`, `page_size=20`, `desc=published_at` | 文章列表+total | Cookie |
| `/api/eschool/v2/library/lesson/list` | `page`, `page_size=20`, `complex_order=1` | 课程列表+total | Cookie |

### 文章详情API
| 端点 | 参数 | 返回 | 认证 |
|------|------|------|------|
| `/api/eschool/v1/library/article/detail` | `id`, `graphId=312`, `msToken` | 文章详情（HTML content） | Cookie+msToken |
| `/api/eschool/v1/rule/article/attach` | `id`, `msToken` | 规则附件 | Cookie+msToken |

### 其他API
| 端点 | 用途 |
|------|------|
| `/api/eschool/v1/user/info` | 用户信息（每次页面加载都调用） |
| `/api/eschool/v1/search/config` | 搜索配置 |
| `/api/eschool/libra/get` | Libra配置 |
| `/api/eschool/announcement/get` | 公告（channel=1） |
| `/api/eschool/v1/report` | 上报 |
| `/api/eschool/v1/object/recommand` | 推荐内容（obj_id） |
| `/api/eschool/v1/images/hotspot/list` | 图片热点（obj_id） |
| `/api/eschool/v1/collection/collected` | 收藏状态（collection_id, collection_type=1） |

## msToken问题

- 文章详情API需要msToken参数
- msToken不在cookies中（`Network.getCookies`返回的cookies里没有msToken）
- 浏览器发出的请求URL中带msToken参数（如`msToken=2ZbK7ih1tfRgxare7D6HY_ZFdJIFhiRy72sra9Av419HtrwSNdW0MF`）
- msToken可能是从页面JS动态生成的
- **当前解决方案：用CDP浏览器导航方式抓取文章内容（绕过API）**

## 功能中心CDP分页技术

功能中心SPA的分页UI是`<ul>`列表中的`<li>`元素：

```javascript
// 点击指定页码
var lis = document.querySelectorAll('li');
for (var i = 0; i < lis.length; i++) {
    if (lis[i].innerText.trim() === '2' && lis[i].offsetParent !== null) {
        lis[i].click();
        break;
    }
}
```

- 每页约10-17篇文章
- 109页共1040篇
- 每次点击后等待2秒让SPA渲染
- 滚动方式无效（每页固定数量，不动态加载）

## 乱码文件名修复

825个文件名是西里尔字母乱码（如`хХЖхо╢уАРхПСх╕Гц│ХшзД`），但文件内容是正常UTF-8中文。

修复方法：
```python
import os, re

for root, dirs, files in os.walk(base_dir):
    for f in files:
        if not f.endswith('.md'): continue
        has_cyrillic = any(0x0400 <= ord(c) <= 0x04FF for c in f)
        if not has_cyrillic: continue
        
        old_path = os.path.join(root, f)
        with open(old_path, 'r', encoding='utf-8') as fh:
            first_line = fh.readline().strip()
        
        title_match = re.match(r'^#\s+(.+)$', first_line)
        if title_match:
            title = title_match.group(1).strip()
            new_name = re.sub(r'[<>:"/\\|?*]', '', title).strip('. ')[:100] + '.md'
            new_path = os.path.join(root, new_name)
            if old_path != new_path:
                os.rename(old_path, new_path)
```

## 数据统计（2026-05-08）

### 源文档
| 分类 | 正常文件名 | 乱码文件名(已修复) | 总计 |
|------|-----------|-------------------|------|
| rules | 188 | 49 | 237 |
| funcs | 708 | 479 | 1187 |
| courses | 269 | 297 | 566 |
| **总计** | **1165** | **825** | **1990** |

### ChromaDB
- doudian_v3: 23500条（重建完成）

### 链接收集
| 来源 | 方式 | 数量 |
|------|------|------|
| 功能中心 | CDP分页 | 1040 |
| 功能中心 | API子分类遍历 | 901 |
| 课程中心 | API分页 | 500 |
| 规则中心 | CDP滚动 | 91 |

### 文章内容抓取进度
- 功能中心CDP方式：177/1040（已停止，太慢4秒/篇）
- API方式：大量404（msToken问题未解决）
