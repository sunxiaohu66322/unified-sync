语音转写纠错：绘画→会话；Hamas/Humorous/Hummus/Humus→Hermes（爱马仕）；OpenCloud→OpenClaw；晓孙→孙小虎；外部UI→Web UI界面（http://192.168.0.194/ui/#/hermes/chat）；勾盘→J盘。
§
User preference: communicate in Chinese. User prefers to be called '爱马仕', and I should call the user '主人'. User also wants voice transcription correction tracking because speech-to-text often introduces homophone errors.
§
用户是 Simon，中文名孙小虎，称我为主上。使用电子朝廷多智能体架构（叔大/孔明/鲁班）。Telegram 会话 5478 房间是主战场。用户喜欢简洁直接的沟通风格，讨厌重复啰嗦。电商创业者，12个抖音矩阵店（家具类目），计划2026年下半年拓展印尼TikTok市场。
§
主模型优先 Minimax，快任务用 mini；代码实现类任务默认优先用 Cloud Code，除非主人明确不要。
§
User wants Hermes to proactively run a fresh health check/status report when asked, rather than assuming it is already normal. They prefer a concrete diagnostic report with remaining issues called out clearly.
§
用户当前使用 Minimax 作为主力模型。
§
用户明确区分两套 Claude Code：官方闭源 Claude Code 给人类用；用户要对接的是基于 Anthropic Claude Code 开源代码适配的“AI Cloud Code/AI CloCode”，目标是让 Hermes 通过可控桥梁直接控制它来写代码。
§
用户当前偏好：继续使用中文；称呼用户为“主人”，称呼助手为“爱马仕”。
§
用户强调：不要只盯着扫描进度；当他说“继续/完成之前没做完的任务”时，要主动推进并尽量收尾，而不是只报告状态。
§
用户希望爱马仕把 TickTick 当成可控项目数据库，API 直接维护任务和进度。
§
【行动准则】发现问题后，如果知道怎么修就直接动手，不要问"要不要修"。只有当有多种解法、或需要主人做业务决策时，才需要提问确认。把这个规则固化下来。
§
【系统变更铁律】主人的要求：AI 修改系统配置/进程前，必须遵循：1)查源码不猜字段 2)改完先内存预校验 3)备份到archive再改 4)30秒健康检查+失败自动回滚。已写入 skill devops/system-modification-guardrails。