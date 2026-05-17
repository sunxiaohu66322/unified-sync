#!/bin/bash
# 抖店知识库变动审计脚本
# 用法: bash kb-change-audit.sh [天数，默认7]

DAYS=${1:-7}
KB_ROOT="/mnt/hdd/knowledge"
SRC_ROOT="${KB_ROOT}/source_docs/doudian"
REPORT_DATE=$(date +%Y-%m-%d)
REPORT_FILE="${KB_ROOT}/变动摘要报告_${REPORT_DATE}.md"

echo "=== 抖店知识库变动审计 ==="
echo "扫描范围: 最近${DAYS}天"
echo ""

# 按目录统计
echo "--- 源文档变动统计 ---"
for dir in rules funcs courses tips; do
  if [ -d "${SRC_ROOT}/${dir}" ]; then
    count=$(find "${SRC_ROOT}/${dir}" -type f -mtime -${DAYS} 2>/dev/null | wc -l)
    total=$(find "${SRC_ROOT}/${dir}" -type f -name "*.md" 2>/dev/null | wc -l)
    echo "  ${dir}: ${count}个变动 / 共${total}篇"
  fi
done

# 外站内容
if [ -d "${KB_ROOT}/source_docs/external" ]; then
  count=$(find "${KB_ROOT}/source_docs/external" -type f -mtime -${DAYS} 2>/dev/null | wc -l)
  echo "  external: ${count}个变动"
fi

# 按日期分组
echo ""
echo "--- 按日期统计 ---"
for i in $(seq 0 $((DAYS-1))); do
  d=$(date -d "-${i} days" +%Y-%m-%d)
  d_next=$(date -d "$(( -i + 1 )) days" +%Y-%m-%d)
  count=$(find "${SRC_ROOT}" -type f -newermt "${d}" ! -newermt "${d_next}" 2>/dev/null | wc -l)
  [ "$count" -gt 0 ] && echo "  ${d}: ${count}个文件"
done

# ChromaDB
echo ""
echo "--- ChromaDB ---"
chroma_count=$(find "${KB_ROOT}/chromadb/" -type f -mtime -${DAYS} 2>/dev/null | wc -l)
chroma_size=$(du -sh "${KB_ROOT}/chromadb/" 2>/dev/null | cut -f1)
echo "  变动文件: ${chroma_count}个, 总大小: ${chroma_size}"

# 脚本变动
echo ""
echo "--- 脚本变动 ---"
find "${KB_ROOT}/scripts/" -type f -mtime -${DAYS} -printf "  %T+ %f\n" 2>/dev/null | sort -r

# 状态文件变动
echo ""
echo "--- 状态文件变动 ---"
find "${KB_ROOT}/" -maxdepth 1 -type f -mtime -${DAYS} -printf "  %T+ %f\n" 2>/dev/null | sort -r

# 列出rules目录变动的文件名（重点关注）
echo ""
echo "--- 规则中心变动文件 ---"
find "${SRC_ROOT}/rules/" -type f -mtime -${DAYS} -printf "  %f\n" 2>/dev/null | sort

echo ""
echo "审计完成。如需生成完整报告，请让Hermes基于以上数据撰写。"
