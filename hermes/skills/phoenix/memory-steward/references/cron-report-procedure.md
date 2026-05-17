# Cron Agent 报告生成流程

## ⛔ 严格按此执行，不要偏离

**步骤1**：运行 cron 命令，等待输出完成
- 实时扫描：`bash run_cron.sh realtime`
- 批处理整理：`bash run_cron.sh batch`

**步骤2**：从预检输出中直接提取数据，格式化成报告。预检已包含所有数据：
- facts.json active/tomb数 → `facts.json: OK:1671active,5tomb,1676total`
- drift值 → `L1/DB漂移: ✅ drift=0`
- REALTIME_CAPTURED队列 → `REALTIME_CAPTURED队列为空` 或列出会话
- truly_missed数 → `truly_missed: N 个会话`
- 0消息BATCH_DIGESTED → 已知常态，无需告警

**步骤2b**：常见输出解读（从扫描日志中提取，不需要额外查询）：
- **"无法获取消息" WARNING**：阶段0/1大量出现时，需区分两种情况：
  - **仅cron会话**：正常现象，cron会话通常无决策内容，不影响记忆提取
  - **包含cli/telegram会话**：⚠️ 非正常——说明 `fetch_messages()` 三级回退全部失败（API不可用 + SQLite锁 + JSON文件缺失），会导致记忆漏提取。根因通常是Hermes网关关闭或state.db被锁。详见 `references/fetch-messages-architecture.md`
  - 报告中应注明受影响的会话来源（cron vs user），而非一律标注"正常"
- **REALTIME_CAPTURED积压**：预检显示"N个非cron会话待处理"——阶段2每轮处理3-5个（LLM调用耗时），积压>50需关注，连续cron轮次会逐步消化。

**步骤3**：输出报告。完成。

## ⛔ 绝对禁止写 `python3 -c` 查询 facts.json 或 steward.db

历史证明100%踩坑（2026-05-14/15/16/17a/17b 五次实测，每次连犯3-4错：路径错→类型错→表名错→列名错）。预检输出已包含所有报告数据，无需额外查询。

2026-05-17b实测：agent在realtime模式下仍写4个python3-c查询（facts.json路径错→表名错→列名错→终于成功），证明仅靠文字警告不够。**如你正准备写python3-c，立即停下，重新读预检输出。**

2026-05-17c实测：agent在realtime模式下**再次**写4个python3-c查询（facts.json路径不存在→表名`facts`不存在应为`memories`→列名`fact_text`不存在应为`content`→`created_at`是float不是string）。预检输出已包含所有数据（active:1554, tomb:5, drift:0），4次查询完全多余。**如你正准备写python3-c，立即停下，重新读预检输出。**

2026-05-18实测：agent在realtime模式下**又**写4个python3-c查询（facts.json路径错→类型错dict非list→captured_at为空→最终按source_session_id找到数据）。预检已输出 `OK:1562active,5tomb,1567total` 和 `drift=0`，扫描日志也输出了 `片段提取完成: 1条记忆 (会话20260518_005121)`。**4次查询完全多余，且全部踩坑（路径→类型→字段→排序）。** 预检+扫描日志已包含所有报告数据。**如你正准备写python3-c查facts.json，立即停下，读预检输出和扫描日志。**

⛔ **batch模式同样适用** — batch预检输出同样包含facts.json统计、drift值、truly_missed数等。不要因为batch输出更少就自作主张用python3查L2/KG详情。2026-05-17a实测：agent在batch模式下连写7个python3 -c查询L2/KG/steward.db，全部踩坑（facts.json路径错→类型错→L2结构误判→KG字段名错→steward.db列名错）。2026-05-17b实测：realtime模式同样踩坑（4次python3-c查询）。

如确需额外查询，必须先读 `references/query-facts-quickstart.md` 和 `references/steward-db-schema.md` 再用 `sqlite3` CLI。

## truly_missed 补救流程

预检输出 `truly_missed: N 个会话` 表示 BATCH_DIGESTED 但未提取记忆的会话数。

- **N < 50**：正常，忽略
- **50 ≤ N < 200**：在报告中标注，建议低峰期补救
- **N ≥ 200**：在报告中标注⚠️，建议尽快补救

补救命令（⚠️ 重操作，会调用LLM批量提取，建议低峰期执行）：
```bash
cd ~/.hermes/memory-steward && bash scripts/detect-missed-extractions.sh --reset
```

预览漏提取会话（不执行补救）：
```bash
cd ~/.hermes/memory-steward && bash scripts/detect-missed-extractions.sh
```

## batch 模式特殊输出解读

batch模式与realtime的核心区别：**没有REALTIME_CAPTURED会话时，只做记忆衰减检查**。

- **"没有REALTIME_CAPTURED会话需要深度整理"**：正常，说明realtime扫描已处理完所有活跃会话
- **"记忆休眠: [N条记忆降级为休眠]"**：衰减检查结果，长期未引用的记忆被降级。报告中列出休眠记忆的主题摘要即可
- **"共提取0条记忆"**：batch模式下常见，因为realtime已先行处理
- **68条记忆休眠**：2026-05-17实测值，涵盖鲁班调试、delegate_task排查、督工系统等历史话题

### batch模式报告应包含

1. 预检状态（同realtime）
2. 记忆衰减结果（休眠条数+主题摘要）
3. 墓碑记忆确认（如有新增）
4. ⚠️项：truly_missed数、KG质量（见下方）

## 知识图谱（KG）已知质量问题

⚠️ 两个KG文件存在结构性问题，报告中应标注：

### knowledge_graph.json — relations内容损坏
- **现象**：300条relations但0个entities，relations内容为对话片段而非结构化实体
- **示例**：`subject: "。而且不要光锁死，就"`, `predicate: "is"`, `object: "说，比如说80%是我感兴趣的"`
- **根因**：KG提取逻辑的分词/切分算法有bug，将对话文本按固定窗口切分而非按语义实体提取
- **影响**：KG查询返回噪声结果，无法用于有效的知识推理

### self_wiring_kg.json — entities无relations
- **现象**：52个entities但0条relations
- **根因**：关系提取逻辑未运行或未写入
- **影响**：实体间关联缺失，KG退化为扁平列表
