---
name: Novel Writer Asset Inventory
description: AI小说生成系统v3.0完整资产清单，含6-Agent流水线、MCP服务器、元素宇宙、暗线时间线等
type: reference
originSessionId: 99e8fd39-4ce2-4dc9-aafa-1f24df57b9fa
---
# AI Novel Writer System v3.0 - 资产说明

## 项目概述
- **路径**: `D:\SimonApp\apps\novel_writer`
- **技术栈**: Python 3.10+ / LangChain 1.0 / LangGraph 1.0 / FastAPI / SQLite
- **主LLM**: 智谱AI GLM-4-flash（DeepSeek/Groq/成人内容API备选）
- **用途**: 6-Agent协作流水线生成完整小说，含世界观构建、角色创建、大纲生成、逐章内容生成。提供MCP服务器供外部AI客户端直接读写小说数据库。

## 核心模块

### agents/ - 6-Agent协作流水线
| Agent | 文件 | 职责 |
|-------|------|------|
| BaseAgent | base.py | 抽象基类，多provider LLM调用，槽位提取/填充 |
| CharacterAgent | character_agent.py | 填充对话/情感/心理活动槽位 |
| SceneAgent | scene_agent.py | 填充场景描写/动作/过渡槽位 |
| SynthesisAgent | synthesis_agent.py | 合并所有Agent输出，统一语气 |
| QualityAgent | quality_agent.py | 禁忌词检查+LLM深度审查，输出JSON质量报告 |
| PolishAgent | polish_agent.py | 终稿润色，自动修复AI写作常见问题 |

**流水线**: 结构 → 角色 → 场景 → 合成 → 质量 → 润色（质量不达标则循环修订）

### graph/ - LangGraph工作流
- `state.py`: NovelState（~40字段TypedDict）、ChapterGenerationState、StyleLearningState
- `workflow.py`: StateGraph编排，START → parse_input → build_world → create_characters → generate_outline → [章节流水线] → END，支持MemorySaver检查点

### database/ - SQLite持久层
- `manager.py`: 7张表（worlds, characters, novels, chapters, styles, learning_materials, plot_threads）

### memory/ - 全局记忆系统
- `global_memory.py`: 5张表（memories, character_states, timeline, world_state, consistency_rules），AI记忆压缩+一致性检查

### engine/ - 暗线时间线引擎
- `timeline_engine.py`: 4张表（character_trajectories, intersections, foreshadowings, inference_logs），角色独立轨迹+交汇检测+伏笔管理

### tools/ - 创意与工具集
| 工具 | 文件 | 功能 |
|------|------|------|
| BrainstormTool | brainstorm.py | 智谱AI生成角色名/地名/物品/对话/反转/角色卡 |
| StoryWizard | story_wizard.py | 8种类型引导式故事创建（玄幻/都市/言情/悬疑/科幻/历史/游戏/奇幻） |
| WebSearchTool | web_search.py | 智谱web_search，支持时事/地点/历史/专业知识 |
| TavilySearchTool | tavily_search.py | Tavily API搜索，AI优化结果 |
| LongContentWriter | long_writer.py | 突破4K token限制，分场景生成~5000字章节 |
| ProgressTracker | progress_tracker.py | 小说进度追踪+Markdown报告 |
| TimelineWorldEngine | timeline_world.py | 角色独立时间线+交汇场景生成 |
| EnhancedCharacterCard | enhanced_character.py | 大五人格模型+上海地标系统+社交网络 |

### prompts/ - 提示词工程
- `master_writer.py`: 大师级写作人设、5类禁忌词零容忍、替换指南、对话4黄金法则、场景感官轮换

### storage/ - 元素宇宙存储
- `element_store.py`: SQLite+JSON混合存储，FTS5全文搜索
- `universe_memory.py`: 元素融合记忆+状态快照+时间线
- `universe_fusion.py`: 从源宇宙提取/定制/融合元素
- `element_universe_db.py`: 参考小说持久化+重分析
- `media_store.py`: 多媒体资产管理（头像/场景图/视频片段）

### integrations/ - 外部集成
- `cherry_studio.py`: Cherry Studio配置发现+API密钥共享+小说导出Markdown+MCP工具封装

### mcp_server/ - MCP服务器（完整版）
- `server.py`: 15个MCP工具（5分析+6创作+4素材管理）+3资源+4提示模板
- `handlers.py`: 所有工具处理器实现
- `run_mcp.py`: CLI入口，支持stdio/http/test三种模式

## 关键根文件
| 文件 | 用途 |
|------|------|
| main.py | CLI入口（serve/demo/test/help） |
| mcp_server.py | 独立MCP服务器（stdio协议），13个工具 |
| quality_optimizer.py | 独立质量分析/修复引擎 |
| cherry_mcp_config.json | Cherry Studio MCP配置 |
| requirements.txt | 依赖清单 |
| .env.example | 环境变量模板 |

## HTML模板（templates/）
index.html, novel_editor.html, novel_analysis.html, universe_studio.html, timeline_editor.html

## 静态资源（static/）
CSS: style.css, novel_editor.css, novel_analysis.css, universe_studio.css
JS: app.js, novel_editor.js, novel_analysis.js, universe_studio.js

## 数据文件（data/）
novel_writer.db, memory_*.db, elements.db, element_universes.db, timeline_engine.db

## 世界观数据（worlds/）
6个JSON文件，从参考小说提取的元素宇宙