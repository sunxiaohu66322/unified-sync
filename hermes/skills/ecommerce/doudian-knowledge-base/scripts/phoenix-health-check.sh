#!/bin/bash
# 凤凰系统（抖店知识库）一键健康检查
# 用法: bash /home/simon/.hermes/skills/ecommerce/doudian-knowledge-base/scripts/phoenix-health-check.sh

set -euo pipefail

KB_ROOT="/mnt/hdd/knowledge"
CHROMA_PATH="$KB_ROOT/chromadb"
SOURCE_DOCS="$KB_ROOT/source_docs/doudian"

echo "═══ 凤凰系统健康检查 ═══"
echo ""

# 1. HDD挂载
echo "[存储]"
if mountpoint -q /mnt/hdd 2>/dev/null; then
    DISK_INFO=$(df -h /mnt/hdd/ | tail -1)
    echo "  磁盘: $DISK_INFO"
else
    echo "  ✗ /mnt/hdd 未挂载!"
fi

# 2. ChromaDB数据大小
echo ""
echo "[ChromaDB]"
if [ -d "$CHROMA_PATH" ]; then
    CHROMA_SIZE=$(du -sh "$CHROMA_PATH" 2>/dev/null | cut -f1)
    echo "  数据大小: $CHROMA_SIZE"
else
    echo "  ✗ ChromaDB目录不存在: $CHROMA_PATH"
fi

# 3. 源文档数量
echo ""
echo "[源文档]"
for dir in rules funcs courses tips; do
    if [ -d "$SOURCE_DOCS/$dir" ]; then
        COUNT=$(find "$SOURCE_DOCS/$dir" -name "*.md" 2>/dev/null | wc -l)
        case $dir in
            rules)   LABEL="规则中心" ;;
            funcs)   LABEL="功能中心" ;;
            courses) LABEL="课程中心" ;;
            tips)    LABEL="Tips" ;;
        esac
        echo "  $LABEL: $COUNT 篇"
    fi
done

# 4. ChromaDB集合状态
echo ""
echo "[向量库]"
python3 -c "
import chromadb
from collections import Counter
client = chromadb.PersistentClient(path='$CHROMA_PATH')
for c in client.list_collections():
    all_data = c.get(include=['metadatas'])
    sources = Counter(m.get('source','unknown') for m in all_data['metadatas'])
    print(f'  集合: {c.name}, 总条数: {c.count()}')
    for s, n in sources.most_common():
        labels = {'rules':'规则中心','funcs':'功能中心','courses':'课程中心','tips':'实战偏方'}
        print(f'    {labels.get(s,s)}: {n}')
" 2>/dev/null || echo "  ✗ ChromaDB连接失败"

# 5. 视频清单
echo ""
echo "[视频资源]"
if [ -f "$KB_ROOT/videos/video_manifest.json" ]; then
    python3 -c "
import json
with open('$KB_ROOT/videos/video_manifest.json') as f:
    data = json.load(f)
print(f'  视频清单: {len(data)} 篇文章含视频')
" 2>/dev/null || echo "  ✗ 视频清单解析失败"
else
    echo "  ✗ 视频清单不存在"
fi

# 6. Cookies
echo ""
echo "[认证]"
if [ -f "$KB_ROOT/doudian_cookies.json" ]; then
    COOKIE_COUNT=$(python3 -c "import json; print(len(json.load(open('$KB_ROOT/doudian_cookies.json'))))" 2>/dev/null || echo "?")
    echo "  Cookies: $COOKIE_COUNT 个"
else
    echo "  ✗ Cookies文件不存在"
fi

echo ""
echo "═══ 检查完成 ═══"
