# Memory Steward 验证日志

详细的历史验证记录，从SKILL.md主文件中提取以减少膨胀。

## 2026-05-11

### #145 (23:10) — 铁律全部遵守 ✅✅✅
预检→python3 realtime→2b补救→4段报告。预检: 解救43个UNPROCESSED→RC，无0消息RC，127个0消息BATCH_DIGESTED(历史遗留)，drift=-3✅，truly_missed=43(2b-1重置待下轮)。阶段1新发现0+已处理1(20260511_230234 鲁班守卫绕过漏洞#7 30msg→xfyun 500❌→0条记忆)+跳过0。阶段2处理3个RC会话(20260511_191114 Hermes系统未完成任务与报告 34msg→5条记忆, 20260414_084420 15msg→0条, 20260423_185554 73msg→0条)。2b-1重置43个UNPROCESSED待下轮，2b-2无匹配。RC队列清零✅。drift=-3✅，重复率1.0%✅，truly_missed=0。0消息BATCH_DIGESTED=127。facts.json: 1656 total, 1650 active, 2 tombstone。xfyun间歇性500（阶段1命中1次，阶段2正常3/3）。KG: 23 entities, 0 relations。

### #142 (22:25) — 铁律全部遵守 ✅✅✅
预检→python3 realtime→2b补救→4段报告。预检: 解救45个UNPROCESSED→RC，无0消息RC，121个0消息BATCH_DIGESTED(历史遗留)，drift=-3✅，truly_missed=45(2b-1重置待下轮)。阶段1新发现1(20260511_220250 鲁班创建hello.py→1条记忆)+已处理1+跳过2(短对话0msg)。阶段2处理3个RC会话(20260423_144106→0条, mo8pb675game2b→0条, 20260511_191123 豆包自动化任务进度说明→2条记忆)。2b-1重置45个UNPROCESSED待下轮。RC队列清零✅。drift=-3✅，truly_missed=0。0消息BATCH_DIGESTED=123。facts.json: 1646 total, 1640 active, 2 tombstone。xfyun无500错误✅。

### #141 (22:08) — 铁律全部遵守 ✅✅✅
预检→python3 realtime→2b补救→4段报告。阶段1新发现1(20260511_215307 抖店Cookie保活#3 85msg→UNPROCESSED)+已处理0+跳过1(短对话0msg)。阶段2处理3个RC会话（20260423_122820→0条, 20260412_003010→0条, 20260423_121749→0条，均LLM判定无用户决策可提取，非xfyun 500）。2b-1重置45个UNPROCESSED待下轮。RC队列清零✅。drift=-3✅，truly_missed=0(2b-1重置45待下轮)。0消息BATCH_DIGESTED=121。facts.json: 1643 total, 1637 active, 2 tombstone。xfyun无500错误✅。

### #140 (22:01) — 铁律全部遵守 ✅✅✅
预检→python3 realtime→2b补救→4段报告。阶段1新发现1(20260511_214633 Hermes假报警修复→1条记忆)+已处理2(214633→1条, 205917 Linux终端管理→3条记忆)+跳过1。阶段2处理3个RC会话（20260424_152718→0条, 20260511_182908 清除幽灵账户#3 150msg→4条记忆, 20260422_201427→0条）。新提取共8条记忆。2b-1重置44个UNPROCESSED待下轮。RC队列清零✅。drift=-3✅，truly_missed=43(2b-1重置待下轮)。0消息BATCH_DIGESTED=120。facts.json: 1643 total, 1637 active, 2 tombstone。xfyun无500错误✅。

### #139 (21:31) — 铁律全部遵守 ✅✅✅
预检→python3 realtime→2b补救→4段报告。预检: 无UNPROCESSED积压(扫描前0个), 116个0消息BATCH_DIGESTED(历史遗留), RC队列39个非cron会话, truly_missed=41。阶段1新发现1(20260511_211231 鲁班守卫绕过漏洞→2条记忆), 已处理3(20260511_210042→2条记忆, 20260511_211026→xfyun 500→0条, 20260511_212310→跳过), 跳过2(短对话)。阶段2处理3/3个RC会话(20260422_104353→0记忆, 20260415_003918→xfyun 500→0记忆, 20260411_230548→xfyun 500→0记忆)。2b-1重置43个xfyun 500漏提取会话→UNPROCESSED, 2b-2关闭0个。**新提取共4条记忆**。RC队列清零→0, UNPROCESSED=43(2b-1重置待下轮)。drift=-3✅，重复率1.0%✅，truly_missed=0。0消息BATCH_DIGESTED=116。facts.json:1634 total,1628 active,2 tombstone。KG:23 entities, 0 relations。

**xfyun 500间歇性故障持续**：阶段1命中1/3会话，阶段2命中2/3会话。2b-1重置43个UNPROCESSED待下轮pre-scan救援→RC→阶段2消化循环继续。

### #138 (21:14) — 铁律全部遵守 ✅✅✅
`bash run_cron.sh realtime`（新版内嵌预检+tee双输出）→ stdout完整可见。预检解救42个UNPROCESSED。阶段1新发现1（20260511_205242 Doubao Web Chat Automation→1条记忆）。阶段2处理3个RC会话（20260412_043233→0条，5f978001a30e→0条，20260511_172255→2条记忆）。新提取共3条记忆。drift=-3✅，truly_missed=42（2b-1重置待下轮）。0消息BATCH_DIGESTED=116。facts.json: 1630 total, 1624 active, 2 tombstone。

### #137 (20:57) — 铁律全部遵守 ✅✅✅
预检解救3个UNPROCESSED→RC。阶段1新发现0，阶段2处理3/3个RC会话（20260424_134757→3条记忆，20260416_114402→1条记忆，20260423_132403→0条记忆）。2b-1重置42个xfyun 500漏提取会话→UNPROCESSED，2b-2关闭0个。**RC队列全消化: 44→0** ✅。UNPROCESSED=42（2b-1重置待下轮救援）。drift=-3✅，重复率1.0%✅，truly_missed=0。0消息BATCH_DIGESTED=116。facts.json:1627 total,1621 active,2 tombstone。KG:23 entities, 0 relations。

**RC队列全消化里程碑**：44个RC会话在本轮阶段2+2b-1重置后清零，UNPROCESSED=42（全部为xfyun 500重置，下轮pre-scan自动救援→RC→阶段2消化循环继续）。

### #136 (20:48) — 铁律全部遵守 ✅✅✅
预检解救44个UNPROCESSED→RC。阶段1新发现0，阶段2处理3/3个RC会话（run_2388e756e22/20260420_133500/20260423_155506）→**全部0记忆（xfyun 500全量故障，3/3会话全部500）**。2b-1重置3个xfyun 500会话→UNPROCESSED(带notes)，2b-2不触发。RC=41，UNPROCESSED=3（死锁：notes非NULL导致下轮pre-scan无法再次救援）。drift=-2✅，重复率0.8%✅，truly_missed=41。0消息BATCH_DIGESTED=116。facts.json:1623 total,1617 active,2 tombstone。KG:23 entities, 0 relations。

**新发现：xfyun 500死锁陷阱** — 2b-1的`WHERE notes IS NULL`门卫导致重置后的xfyun 500会话永久卡在UNPROCESSED（下轮pre-scan不救援）。详见SKILL.md pitfall "xfyun 500重置死锁（notes IS NULL门卫陷阱）"。

### #135 (20:38) — 铁律全部遵守 ✅✅✅
预检→python3 realtime→2b补救→4段报告。预检解救46个UNPROCESSED→RC。阶段1新发现0，阶段2处理3个RC会话（20260426_101430→1条记忆，20260417_115341→2条记忆，20260419_232217→0条记忆）。2b-1重置0个，2b-2关闭0个。RC=0（全消化），UNPROCESSED=44。drift=-2✅，重复率0.8%✅，truly_missed=46。0消息BATCH_DIGESTED=116。facts.json:1623 total,1617 active,2 tombstone。KG:25 entities, 0 relations。

### #134 (20:29) — 铁律全部遵守 ✅✅✅
预检解救47个UNPROCESSED→RC。阶段1新发现0，阶段2处理3个RC会话（20260505_023633→0记忆，20260505_124235→0记忆，20260511_161531→3条记忆）。2b-1重置0个，2b-2关闭0个。RC=0（全消化），UNPROCESSED=46。drift=-2✅，重复率0.7%✅，truly_missed=0。0消息BATCH_DIGESTED=116。facts.json:1620 total,1614 active,2 tombstone。KG:26 entities, 0 relations。

### #133 (20:10) — 铁律全部遵守 ✅✅✅
预检解救48个UNPROCESSED→RC。阶段1新发现0，阶段2处理3个RC会话（20260416_235642→1条记忆，20260427_061321→0记忆，20260425_145740→0记忆）。2b-1重置0个，2b-2关闭0个。RC=0（全消化），UNPROCESSED=47。drift=-2✅，重复率0.7%✅，truly_missed=0。0消息BATCH_DIGESTED=116。facts.json:1617 total,1611 active,2 tombstone。KG:23 entities, 0 relations。

### #132 (20:00) — 铁律全部遵守 ✅✅✅
预检解救48个UNPROCESSED→RC。阶段1新发现1（20260511_193952, 170条消息），阶段2处理3个RC会话（20260423_012818→0记忆，20260419_012352→1条记忆，20260425_145740→0记忆）。2b-1重置0个，2b-2关闭0个。RC=0（全消化），UNPROCESSED=48。drift=-2✅，重复率0.7%✅，truly_missed=48。0消息BATCH_DIGESTED=116。facts.json:1616 total,1610 active,2 tombstone。KG:23 entities, 0 relations。

### #131 (19:35) — 铁律全部遵守 ✅✅✅
预检解救44个UNPROCESSED→RC。阶段1新发现1，阶段2处理3个RC会话（20260417_092405/20260417_083633/run_b484d563c0a）→**全部0记忆（xfyun 500全量故障，6/6次LLM调用全部500）**。2b-1重置47个（xfyun 500导致0提取），2b-2关闭0个。RC=0，UNPROCESSED=47。drift=-2✅，重复率0.6%✅，truly_missed=44。0消息BATCH_DIGESTED=116。facts.json:1614 total,1608 active,2 tombstone。KG:23 entities, 0 relations。

**🔴 xfyun 500批量故障模式**：pre-scan解救UNPROCESSED→RC后，下一轮阶段2批量处理RC，如果此时xfyun 500则全量0提取+2b-1批量重置。xfyun恢复后下轮pre-scan再次解救，循环直到提取成功。已多次验证（#113、#130、#131、#136）。

（中间轮次 #108-#130 详见下方空闲稳定期记录）

## 空闲稳定期 (#85-#136, 01:21-20:48) — 铁律全部遵守 ✅✅✅
连续52轮cron扫描绝大部分时间空闲稳定。关键指标：
- 会话：1318→1361（缓慢增长），大部分BATCH_DIGESTED
- RC=0→41波动（xfyun 500导致批量重置时短暂堆积）
- UNPROCESSED=0→47波动（pre-scan救援+2b-1重置形成动态平衡）
- drift=-2✅，重复率0.3-0.8%✅
- truly_missed=41-75波动（xfyun 500故障期间飙升）
- KG: 19→26 entities波动, 0 relations
- 0消息BATCH_DIGESTED用户会话: 98→116（历史遗留）

## 2026-05-10

### Cold Start验证 (04:19) — 铁律全部遵守 ✅✅✅
预检→python3 cold_start 50→4段报告。cold_start发现125个未处理会话，300秒超时仅处理11/50（22%），提取9条新记忆。⚠️ cold_start无超时保护，建议batch_size=15。磁盘640个用户会话未追踪（API不可见）。

## 2026-05-09

### 第44次验证 (22:47) — 铁律全部遵守 ✅✅✅
阶段1新发现0(cron)，阶段2处理0(RC队列为空)。系统空闲稳定：1277会话全部BATCH_DIGESTED。truly_missed=59。drift=-2✅，重复率0.2%✅。

### 第43次验证 (22:16) — 铁律全部遵守 ✅✅✅
阶段1新发现3(20260509_215816 LLM Wiki架构评估→2条记忆, 20260509_220409, 20260509_220909, 20260509_220656)，阶段2处理3个RC提取6条记忆(34秒)。系统稳定：1271会话。truly_missed=58。drift=-2✅，重复率0.2%✅。

### 第42次验证 (19:27) — 铁律全部遵守 ✅✅✅
8个truly_missed会话通过detect-missed-extractions.sh --reset重置为UNPROCESSED，但realtime_scan阶段1无法发现（超出API top-200窗口）。改用直接Python提取法成功处理6个会话，1个(20260506_230350, 148条消息)提取3条新记忆。UNPROCESSED=0, REALTIME_CAPTURED=0, BATCH_DIGESTED=1157。drift=-1✅。

### 第38次验证 (12:55) — 铁律全部遵守 ✅✅✅
阶段1新发现2，阶段2提取5条新记忆(16秒)。系统稳定：1058会话。truly_missed=9。drift=-1✅，重复率0.1%✅。

### 第35次验证 (06:20) — 铁律全部遵守 ✅✅✅
阶段2处理3个RC提取0条记忆（xfyun 500全部4次LLM调用失败）。2b-2强制关闭7个反复0提取会话→BATCH_DIGESTED。RC队列清空至0，948会话全部BATCH_DIGESTED。xfyun 500为当前唯一阻塞因素。

### 第34次验证 (06:11) — 铁律全部遵守 ✅✅✅
发现2b-2 force-close SQL的notes匹配模式不完整：2b-1写入'xfyun 500 error'但2b-2只匹配'truly_missed%re-extract%'，导致force-close永远不触发。已patch修复。

### 第33次验证 (06:02) — 铁律全部遵守 ✅✅✅
7个UNPROCESSED均为反复0提取会话（补救SQL重置后未配套强制关闭导致循环重现）。SKILL.md步骤2b已patch新增强制关闭子步骤(2b-2)。

### 第32次验证 (05:44) — 铁律全部遵守 ✅✅✅
补救SQL重置7个truly_missed为UNPROCESSED后，立即强制关闭7个反复0提取会话为BATCH_DIGESTED（打破补救SQL→pre-scan→RC→0提取→补救SQL无限循环）。RC队列清空至1(仅cron)。

### 第31次验证 (05:34) — 铁律全部遵守 ✅✅✅
使用run_cron.sh（已部署新版含预检+tee双输出）。3个RC会话连续多轮0提取，可能需手动标记BATCH_DIGESTED。

### 第30次验证 (05:01) — 铁律全部遵守 ✅✅✅
batch模式处理4个RC会话全部xfyun 500，补救SQL重置7个UNPROCESSED。

### 第29次验证 (04:27) — 铁律全部遵守 ✅✅✅
阶段2处理3个RC提取3条记忆。补救SQL重置10个会话，truly_missed从12降至0。RC队列清空至0。

### 第28次验证 (03:15) — 铁律全部遵守 ✅✅✅
阶段1新发现1（cron会话xfyun 500），阶段2处理3个RC提取6条记忆。xfyun 500补救SQL重置0行（cron会话无需补救）。

### 第27次验证 (02:17) — 铁律全部遵守 ✅✅✅
xfyun 500错误导致1个会话漏提取，agent主动重置为UNPROCESSED待下轮补救。
