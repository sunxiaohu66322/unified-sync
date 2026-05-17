# Phoenix facts.json 数据结构

## 文件位置
`~/.hermes/phoenix/data/memory/facts.json`

## 顶层结构
```json
{
  "facts": [...],           // 主事实列表
  "corrections": [...],     // 纠正记录
  "luban_command_guard_v1.1": {...},  // 特定守卫数据
  "novnc_fix_2026-05-09": {...}       // 特定修复记录
}
```

## 单条 fact 字段
```json
{
  "content": "事实内容文本",
  "category": "project|preference|context|...",
  "importance": 8,                   // 整数1-10，不是float
  "source_session_id": "20260512_...",
  "source": "active_decision",       // 来源标签（active_decision/memory_steward等）
  "source_type": "active_decision",  // 来源类型
  "timestamp": 1778616636.8239517,   // Unix float（⚠️字段名是 timestamp，不是 timestamp_unix）
  "timestamp_human": "2026-05-12 ...",
  "status": "active|tomb",           // 默认active
  "permanent": false                 // 是否永久记忆（部分记录有）
}
```

> ⚠️ **字段名勘误**：`timestamp` 不是 `timestamp_unix`。2026-05-14 实测确认 facts.json 中字段名为 `timestamp`（Unix float）。steward.db 的 memories 表中列名才是 `timestamp_unix`。两处字段名不同，查询时注意区分数据源。

## 查询示例
```python
import json, datetime
with open('/home/simon/.hermes/phoenix/data/memory/facts.json') as f:
    data = json.load(f)
facts = data['facts']
active = [f for f in facts if f.get('status', 'active') == 'active']
# 按时间排序（⚠️字段名是 timestamp，不是 timestamp_unix）
recent = sorted(active, key=lambda x: x.get('timestamp', 0), reverse=True)[:10]
for f in recent:
    print(f"[{f.get('timestamp_human','')}] {f.get('category','?')}: {f.get('content','')[:80]}")

# 查询今日新增（⚠️ timestamp 是 Unix float，用日期前缀匹配 timestamp_human）
today = datetime.datetime.now().strftime('%Y-%m-%d')
today_facts = [f for f in active if f.get('timestamp_human','').startswith(today)]
print(f'今日新增: {len(today_facts)}条')
```

## ⚠️ 常见踩坑

1. **路径错误**：正确路径是 `~/.hermes/phoenix/data/memory/facts.json`（注意 `memory/` 子目录），不是 `~/.hermes/phoenix/data/facts.json`
2. **顶层是dict不是list**：`json.load()` 返回的是 dict，必须 `data['facts']` 取列表。直接遍历会报 `AttributeError: 'str' object has no attribute 'get'`
3. **排序用timestamp（float）**：facts.json 中字段名是 `timestamp`（不是 `timestamp_unix`！steward.db 的 memories 表列名才是 `timestamp_unix`，两处不同）。`timestamp_human` 字段格式为 `"2026-05-06 22:55"`，排序用 `timestamp`（Unix float）更可靠
4. **查询前先读本文档**：避免反复试错，先看结构再写代码
5. **没有 updated_at 字段**：facts.json 中不存在 `updated_at` 字段，筛选最近N小时数据必须用 `timestamp`（Unix float）做数值比较，或用 `timestamp_human` 做字符串前缀匹配。❌ `f.get('updated_at')` 永远返回 None
6. **没有 captured_at 字段**：facts.json 中不存在 `captured_at` 字段，排序/筛选用 `timestamp`（Unix float）。`captured_at` 只存在于 steward.db 的 `memories` 表（列名 `created_at`），facts.json 中对应字段是 `timestamp`
7. **timestamp 是 float 不是 str**：`timestamp` 字段是 Unix float（如 `1778616636.8239517`），不能对它做字符串切片操作（如 `f.get('timestamp','')[:16]` 会报 `TypeError: 'float' object is not subscriptable`）。格式化显示用 `timestamp_human` 字段，排序/筛选用 `timestamp` 数值比较
8. **timestamp=0 的幽灵记录**：facts.json 中有大量早期批量导入的记忆 `timestamp=0`（约占10%+），按时间排序时会排到最前面导致"最新N条"返回错误结果。**查询最新记忆必须先过滤 `timestamp > 0`**：
   ```python
   # ✅ 正确：过滤零值再排序
   valid = [f for f in active if f.get('timestamp', 0) > 0]
   recent = sorted(valid, key=lambda x: x['timestamp'], reverse=True)[:5]
   
   # ❌ 错误：不过滤零值，零值记录排到最前
   recent = sorted(active, key=lambda x: x.get('timestamp', 0), reverse=True)[:5]
   ```

## 注意事项
- `timestamp` 是 Unix float，不是字符串，排序时直接比较数值（⚠️字段名是 `timestamp` 不是 `timestamp_unix`；steward.db memories 表的列名才是 `timestamp_unix`）
- `status` 字段可能不存在（默认为 active）
- facts.json 中 status 值为 `'tomb'`（不是 `'tombstone'`！steward.db memories 表中是 `'tombstone'`，两者不同）
- steward.db memories 表有三种状态：`active` / `suspended` / `tombstone`（suspended 为衰减中间态，2026-05-16 实测有465条），facts.json 只看到 `active` / `tomb` 两种
- `content` 字段是事实正文，不是 `fact`
- `importance` 是整数 1-10，不是 float 0-1
- `permanent` 布尔字段标记永久记忆（部分记录有）
- 预检脚本输出的 `facts.json: OK:1671active` 来自此文件
