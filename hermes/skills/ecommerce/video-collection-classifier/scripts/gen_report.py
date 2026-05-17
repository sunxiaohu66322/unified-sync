#!/usr/bin/env python3
"""
视频分类报告生成器
读取 video_classification.json，生成人类可读的 Markdown 报告。

用法：
  python3 gen_report.py
  输出: /tmp/video_classification_report.md
"""
import json
from datetime import datetime

INPUT_FILE = '/tmp/video_classification.json'
OUTPUT_FILE = '/tmp/video_classification_report.md'

def main():
    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    meta = data['metadata']
    cats = data['classification']
    
    lines = []
    lines.append("# 抖音收藏视频分类报告")
    lines.append(f"\n生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append(f"总计：{meta['total']} 个视频\n")
    
    lines.append("## 分类统计\n")
    lines.append("| 分类 | 数量 | 说明 |")
    lines.append("|------|------|------|")
    for cat, count in meta['categories'].items():
        desc = meta['description'].get(cat, '')
        lines.append(f"| {cat} | {count} | {desc} |")
    
    lines.append("")
    
    cat_order = ['1_OpenClaw优化', '2_Hermes优化', '3_未来提升', '4_过时']
    for cat in cat_order:
        items = cats.get(cat, [])
        lines.append(f"\n## {cat}（{len(items)}个）\n")
        for i, item in enumerate(items, 1):
            title = item.get('title', item.get('full_title', ''))[:100]
            lines.append(f"{i:3d}. [{item['id']}] {title}")
    
    lines.append("\n---")
    lines.append("\n**等主人确认后再执行转移/删除操作！**")
    
    report = '\n'.join(lines)
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"报告已生成: {OUTPUT_FILE}")
    print(f"总字数: {len(report)}")

if __name__ == '__main__':
    main()
