#!/usr/bin/env python3
"""
视频字幕分类脚本 V2
基于标题内容做智能分类，四类：
1. OpenClaw Code优化有用
2. Hermes系统优化有用
3. 未来提升有用
4. 完全过时

用法：
  1. 先SSH导出标题到 /tmp/video_titles.txt
  2. python3 classify_videos.py
  3. 输出 /tmp/video_classification.json + 控制台报告
"""
import json
import re
import sys

INPUT_FILE = '/tmp/video_titles.txt'
OUTPUT_FILE = '/tmp/video_classification.json'

def classify_video(title):
    t = title.lower()
    id_match = re.match(r'^(\d+)', title)
    vid = id_match.group(1) if id_match else "unknown"
    
    # === 先排除：完全过时/无关 ===
    outdated_strict = [
        'switch游戏', '笼中窥梦', '单机游戏', '亲子游戏',
        '小学生早餐', '不开火美食', '微波炉美食', '早餐',
        '鱼营养', '大脑有益处', '阿尔茨海默', '健康科普破圈',
        '火炬之光', '游戏推荐',
        '小米mimo', '小米大模型',
        '无标题追加',
        'ai率降重', '降重工具',
        '长篇小说', '网文',
        '试卷分析', '提分',
        '家庭教育', '孩子天赋',
        'gpt 5.4在小龙虾', '小龙虾里的回复长度',
    ]
    for kw in outdated_strict:
        if kw in title:
            return '4_过时', vid
    
    # === Hermes 系统优化（严格匹配） ===
    hermes_strict = ['hermes', '爱马仕']
    for kw in hermes_strict:
        if kw in t:
            return '2_Hermes优化', vid
    
    # === OpenClaw Code 优化 ===
    openclaw_core = [
        'openclaw', '龙虾', '养虾', '训虾', 'qclaw',
        'claude code', 'claudecode', 'claude_code',
        'claude桌面', 'claude桌面端',
        'vibecoding', 'vibe coding', 'vibe_code',
        'codex',
        'oh-my-claudecode', 'omc',
        'everything claude', 'ecc',
        'superpowers', 'superpower',
        'gstack', 'openwolf',
        'gsd工作流', 'get shit done',
        'ralph loop', 'ralph',
        'darwin-skill', 'darwin skill',
        'browser harness',
        'ui-ux-pro-max', 'ui ux pro',
        '女娲skill', '女娲技能',
        'agent-skills', 'agent skills',
        'skillcreator', 'skill创建',
        'spec模式', 'spec先',
        'claude hud',
        'plan mode', 'plan模式',
        'agent teams',
        'worktree',
        'code-review-graph', 'gitnexus',
        'gitingest',
        'deepseek-tui', 'deepseek tui',
        'claude design', 'open design',
        'skillhub',
        'impeccable',
        'rtk优化', 'rtk不是',
        'symphony编排',
        'page agent',
        'anything-cli', 'anything claude',
        'browser-cli', 'webmcp',
        'agentation',
        'obsidian web clipper', 'obsidian cli',
        'workbuddy', 'work buddy',
        'graphify', 'turrix cua',
        'scrapling', 'opendataloader',
        'voxcpm', 'voxcpm2',
        'cube sandbox', '沙箱',
        'warp终端', 'n8n', 'astrbot',
    ]
    for kw in openclaw_core:
        if kw in t:
            return '1_OpenClaw优化', vid
    
    # Claude相关正则模式
    claude_patterns = [
        r'claude\s*code', r'cc技巧', r'cc使用', r'cc配置',
        r'claude.*技能', r'claude.*插件', r'claude.*配置',
        r'claude.*优化', r'claude.*效率', r'claude.*省钱',
        r'claude.*token', r'claude.*成本', r'claude.*教程',
        r'claude.*进阶', r'claude.*实战', r'claude.*指南',
        r'claude.*命令', r'claude.*指令', r'claude.*操作',
        r'claude.*安装', r'claude.*推荐', r'claude.*测评',
        r'claude.*实测', r'claude.*功能', r'claude.*并行',
        r'claude.*多agent', r'claude.*团队', r'claude.*工作流',
        r'claude.*重构', r'claude.*写代码', r'claude.*操控',
        r'claude.*直连', r'claude.*浏览器', r'claude.*第二大脑',
        r'claude.*知识库', r'claude.*记忆', r'claude.*汉化',
        r'claude.*中文', r'claude.*小白', r'claude.*新手',
        r'claude.*满配', r'claude.*精装', r'claude.*爆改',
        r'claude.*全家桶', r'claude.*终极', r'claude.*完整',
        r'claude.*保姆级', r'claude.*入门', r'claude.*半途',
        r'claude.*摆烂', r'claude.*闭环', r'claude.*招聘',
        r'claude.*员工', r'claude.*不听话',
        r'skill.*推荐', r'skill.*必装', r'skill.*测评',
        r'skill.*管理', r'skill.*迭代', r'skill.*评分',
        r'skill.*开源', r'skill.*神器',
        r'skills.*推荐', r'skills.*必装', r'skills.*有用',
        r'skills.*装', r'技能.*推荐', r'技能.*必装',
        r'技能.*管理', r'技能.*迭代', r'技能.*评分',
        r'技能.*开源', r'技能.*神器', r'技能包',
        r'vibe\s*coding', r'vibecoding',
    ]
    for pat in claude_patterns:
        if re.search(pat, t):
            return '1_OpenClaw优化', vid
    
    # === 未来提升有用 ===
    future_core = [
        'mcp', 'agent架构', '多agent', '多智能体',
        'agent通信', 'agent协作', 'agent编排',
        '浏览器自动化', 'browseruse', 'playwright',
        'obsidian', '第二大脑', '知识管理', '知识库',
        'notebooklm',
        '提示词', 'prompt', '上下文工程', '意图工程', '规格工程',
        'ai编程', 'ai工具', 'ai效率',
        'tdd', 'bdd', '测试驱动',
        '代码审查', 'code review',
        '架构思维', '模块化',
        '知识图谱',
        'rpa', '自动化办公', '办公自动化',
        '智能体框架', 'agent框架',
        'dify', 'crewai', 'autogen', 'langgraph',
        'deepseek', 'gemini',
        '大模型', '模型部署', '本地部署',
        'api', '免费api',
        '工作流', 'workflow',
        '爬虫', '数据采集',
        '语音合成', 'tts',
        '视频理解',
        '个人支付', '支付系统',
        '跨境电商', '电商agent', 'accio',
        '抖店', '电商运营', '电商干货',
        'ai视频', '视频生成',
        '设计工具', 'ai设计',
        '独立开发', '一人公司', '超级个体',
        '开源项目', 'github',
        '免费大模型', '英伟达',
        '火山方舟', 'glm', 'kimi',
        'markdown粘贴', 'office格式',
        '数据抓取', '数据分析',
        '前端自动化', '前端测试',
        '网页agent', '网页自动化',
        'cli命令', '万物cli',
        '多agent产品', '多agent趋势',
        'ai工程化', '软件工程',
        '开源技能',
        'ai创业', 'ai搞钱',
        'ai效率', 'ai提效',
        'ai工作流', 'ai自动化',
        'ai办公', 'ai协作',
        'ai团队', 'ai员工',
        'ai助手', 'ai助理',
        'ai智能体', 'ai agent',
        'ai编程', 'ai开发',
        'ai设计', 'ai创作',
        '重构', '架构',
        '原子', '分子', '化合物', '分层编排',
        'deerflow', '字节开源',
        '个人收款', '开源支付',
        'ai协作方式', 'ai工作体系',
        'ai落地', '知识库搭建',
        '网页变agent', '网页转ai',
        'linux', 'windows软件',
        '自主进化', '学习循环',
        'ai编程省', 'token省',
        '代码库整理',
        'qwen3.6', '无审查模型',
        'deepseek v4',
        'gpt 5.5', 'glm 5.1', 'kimi k2',
        '模型对比',
        'ai编程工作流',
        'vibe coding工具栈',
        'ai编程技巧',
        'agent框架',
        '开源神器',
        'ai操控', '操控app',
        '一键增强',
        'skill不是问题', '没有工作流的skill',
        '纯视觉gui', 'gui操作模型',
        'rpa', '自动化',
        'wordpress',
        'linux图形化', 'linux浏览器',
    ]
    for kw in future_core:
        if kw in t:
            return '3_未来提升', vid
    
    # 兜底：无法明确分类的归入未来提升（宁可多保留）
    return '3_未来提升', vid


def main():
    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        lines = [l.strip() for l in f.readlines() if l.strip()]
    
    categories = {
        '1_OpenClaw优化': [],
        '2_Hermes优化': [],
        '3_未来提升': [],
        '4_过时': []
    }
    
    for line in lines:
        cat, vid = classify_video(line)
        categories[cat].append({
            'id': vid,
            'title': line[:120],
            'full_title': line
        })
    
    # 输出统计
    print("=" * 60)
    print("视频分类统计")
    print("=" * 60)
    for cat, items in categories.items():
        print(f"\n{cat}: {len(items)} 个视频")
        print("-" * 40)
        for i, item in enumerate(items, 1):
            print(f"  {i:3d}. [{item['id']}] {item['title'][:80]}")
    
    # 保存JSON
    result = {
        'metadata': {
            'total': len(lines),
            'categories': {cat: len(items) for cat, items in categories.items()},
            'description': {
                '1_OpenClaw优化': '对OpenClaw Code优化有作用的视频',
                '2_Hermes优化': '对Hermes系统优化有用的视频',
                '3_未来提升': '对未来提升有用的视频',
                '4_过时': '完全已经过时的信息'
            }
        },
        'classification': categories
    }
    
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    
    print(f"\n\n分类结果已保存到: {OUTPUT_FILE}")


if __name__ == '__main__':
    main()
