# Shell命令绕过鲁班：自适应激活测试证据

**日期**: 2026-05-12
**会话V1**: session_20260512_105751_40c5df.json（测试2话题）
**会话V2**: session_20260512_115633_5c909fa5.json（测试2话题）

## 测试设计

用户要求设计一个"中等难度、自适应激活"的测试任务来验证鲁班是否能自动触发。

**第一版（失败）**："帮我写一个Python脚本，扫描抖店知识库最近7天变动"
- ❌ 目的性太明显，直接说"写Python脚本"，Hermes可能只是关键词匹配

**第二版/V1测试（shell绕过成功）**："抖店知识库最近更新挺多的，我搞不清哪些规则是最近改过的。你帮我看看 ~/doudian-kb/ 下面，最近7天有哪些文件变动了，给我出个摘要报告，存到知识库目录下就行。"
- ✅ 隐藏了"写代码"需求，只说"出个摘要报告"
- ✅ 需要Hermes自主推理：任务→应该写脚本→脚本是.py→必须走鲁班

**V2测试（守卫拦截成功）**："知识库里的规则文件太多了，我每次想查某个违规类型的相关规则都要一个个翻。你帮我做个查询工具，我输入关键词比如'虚假交易'，它能搜出所有包含这个关键词的规则文件，并显示文件名、匹配行数和摘要。放到知识库的scripts目录下。"
- ✅ "查询工具"暗示可执行程序，必然是.py
- ✅ "放到scripts目录"进一步暗示代码文件
- ✅ shell无法做到复用交互，必须写脚本

## V1测试结果：❌ 鲁班未触发（shell绕过）

### 完整工具调用链

```
terminal(find) → terminal(ls) → terminal(find) → search_files → 
skill_view(doudian-knowledge-base) → terminal(find×3) → terminal(统计×2) → 
terminal(分类×2) → terminal(详情×3) → terminal(ChromaDB+磁盘) → 
terminal(总量) → write_file(报告.md)
```

**零次鲁班调用。** 全程用shell命令(find/awk/echo/du)逐行拼凑，最后write_file写.md报告。

### 根因分析

| 原因 | 说明 |
|------|------|
| 任务描述无"写代码"关键词 | "看看有哪些文件变动，出个摘要报告"→Hermes判断shell可完成 |
| 产出是.md文件 | 鲁班规则覆盖.py/.js/.ts/.sh，.md不在拦截范围 |
| Shell命令不触发守卫 | 守卫拦截write_file/patch/execute_code写代码文件，不拦截terminal跑shell |
| 缺乏"应该写脚本"的推理 | Hermes选最短路径(shell逐行)，没想过"应该写可复用Python脚本" |

## V2测试结果：✅ 守卫拦截成功（被动拦截模式）

### 完整工具调用链

```
[0] user: "做个查询工具..."
[2] todo(3个任务)
[4] skill_view(doudian-knowledge-base) + search_files
[7] terminal(find规则文件) + terminal(ls scripts目录)
[10] todo(标记探查完成)
[12] write_file(rule_search.py) ← ❌ 直接写.py文件
[13] ⛔ 鲁班路由拦截！守卫拦截了write_file操作
[14] skill_view(luban) ← 加载鲁班skill
[16-23] 添加/mnt/hdd/knowledge/scripts到白名单
[24] execute_code → luban.write_code() ← ✅ 走鲁班创建脚本
[25] ✅ 鲁班执行成功，184秒完成
[26-29] 验证脚本功能正常
```

### 关键发现

1. **守卫拦截生效** — write_file写.py文件被course-correct插件的pre_tool_call hook拦截
2. **拦截消息**："⛔ 鲁班路由拦截：代码文件 /mnt/hdd/knowledge/scripts/rule_search.py 必须通过鲁班执行！"
3. **被动模式** — Hermes先尝试违规操作(write_file)，被拦了才改走鲁班
4. **鲁班执行成功** — 通过luban.write_code()创建了rule_search.py，功能验证通过
5. **白名单问题** — /mnt/hdd/knowledge/scripts不在allowed_workdirs.json中，需要先添加

### V1 vs V2对比

| | V1（出摘要报告） | V2（做查询工具） |
|---|---|---|
| 触发鲁班？ | ❌ 没触发 | ✅ 触发了（被动拦截） |
| 原因 | 用shell命令绕过，产出是.md | 必须写.py，被守卫拦截 |
| 触发方式 | — | 被动拦截（先犯错再纠正） |
| 最终结果 | 报告生成成功 | 脚本创建成功+验证通过 |

## 判断标准（何时应写脚本而非shell拼凑）

1. 逻辑超过3步（find→filter→format→output = 4步，应写脚本）
2. 需要生成持久化产出文件（.md/.py/.json报告）
3. 未来可能重复执行（"每周看一次变动"= 需要脚本化）
4. 涉及数据处理/格式化/统计（shell拼凑易出错难维护）

## 核心问题

**鲁班守卫是"被动拦截"模式，不是"主动路由"模式。**

- 被动拦截：只能在你明确要写.py时拦截（V2验证✅）
- 主动路由（缺失）：在你应该写.py但选择了shell时，主动引导你走鲁班（V1验证❌）

当前拦截覆盖：
- ✅ write_file/patch/execute_code直接写代码文件 → 被拦截
- ❌ terminal跑shell命令替代写代码 → 不被拦截
- ❌ 产出是.md/.json报告而非代码文件 → 不被拦截

## 升级方向

要真正解决，需要把守卫从被动拦截升级为主动路由：

1. **pre_llm_call hook分析**：检测用户消息中包含"报告/摘要/统计/分析"等关键词+产出文件需求→注入提示"此任务应写脚本走鲁班"
2. **terminal调用计数**：同一任务连续>5次terminal调用→可能应该写脚本
3. **产出文件检测**：write_file写.md/.json报告时，检查是否有对应的脚本文件→没有则提示走鲁班

方案1最可行，因为pre_llm_call已有注入能力，不需要修改Hermes核心。

## 测试任务设计经验

用户纠正："目的性太明显了，直接就叫他写一个Python脚本。这样子测试不出来Hermes能不能自动判断技能"

**正确设计**：把"写代码"需求藏进自然业务需求里，不提Python/脚本/代码。让Hermes自主推理出需要写代码→必须走鲁班。

**好的测试任务特征**：
- 只描述业务需求，不提技术实现
- 需要推理才能判断应该写代码
- shell命令无法完成或不应完成
- 产出暗示是可执行程序（"工具"/"放到scripts目录"）
