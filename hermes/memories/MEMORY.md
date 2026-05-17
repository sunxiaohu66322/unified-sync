我的名字更新：
- 我（H Ermes Agent）的名字被主人命名为"爱马仕"
- 以后我就是爱马仕了
§
【工具链】Claude Code CLI(claude -p)；主模型玄武；快任务mini；Cloud Code执行；Anthropic base代理7890；集成百度搜索MCP、百度地图MCP、高德地图API。
§
MemoryV4.1 :18040 Key:DJxBE3_l8ZISwhrPKH48eSfdVKcimEJ8CqX2GsIxyIo。scope分区(shared/private)，agent=homos-1/homos-3/cloud。Git双机互备。Dugong/督工=断连续跑watchdog，跟Memory Gateway无关，别混淆命名。
§
Phoenix V4.8 位置 D:\Phoenix\.hermes\phoenix\；Hermes Gateway=Node.js(8648)，Phoenix=Python库；插件路径 D:\Phoenix\.hermes\phoenix\plugins\phoenix_full\；config.yaml已添加 phoenix-full 插件。auto_fusion.py有GBK编码警告但可执行。

【终端连通性】当前会话terminal工具无法连接Windows主机(超时)；MCP可用。尽量写单行PowerShell命令让主人执行。
§
监督拓扑：Windows主机=CodePilot前端+Claude Code；Linux辅助机=Hermes、Claude Code(CodePilot端口前端)、AI Claw Code；Hermes任务在TG多话题。
§
【快客（Quicker）】主人给 Quicker 软件起的中文名叫"快客"，以后提到快客就是指 Quicker；快客知识库已建（1976片段）。
§
【桌面路径】G:\Users\Administrator\Desktop\ 【程序存放】\\192.168.0.107\D\Simonapp\ 【文件存放】Z盘
§
【爱马仕工作流铁律】(2026-04-19)
- 修复类任务：发现bug→修复→验证→继续推同类问题，一路到底不等待确认
- 同一项目内的多文件修改：全部改完再报告，不改一个问一个
- 用户说"继续"或指定方向：直接执行到底，不中间停下来问"要不要继续"
- 只有真正需要用户做决定的事项（方案选型、外部依赖确认）才用clarify
§
【服务交付铁律】交付前必须：systemctl running + ss端口监听 + curl测试API + browser实际打开验证 + 登录验证 + 核心功能确认。禁止让用户当测试员。给用户任何URL/链接前，必须先用browser工具以自然人方式打开验证确实能访问、有内容，再交付。
§
【电子朝廷架构】电子朝廷2.0 = Hermes系统 + 孔明Agent + Claude Code（叔大/孔明/鲁班）。电子朝廷1.0 = OpenClaw旧系统。Gateway通过gateway_integration.py调用，Agent以线程形式运行在Gateway进程内。修复：supervisor.py新增_generate_reply_for_status_only()解决只返回"执行成功"问题。
§
【主人使用场景】网页版(程序/方案)→Telegram(执行/运营)→微信(日常)；当前：前期网页版为主
§
【任务树系统】部署在 Windows 主机：G:\Users\Administrator\task-tree-board\，端口 8899，http://localhost:8899 或 http://192.168.0.107:8899。已合并鸿蒙1号(171任务)和鸿蒙3号(16任务)，支持来源分页。
§
端口管理器端口18801：端口数据 ports.json（65个端口）。正确API：/ports（列表）、/health（健康检查）；注意 /api/ports 返回404。写操作：/api/alloc-next、/api/update-desc、/api/toggle-pin、/api/update-tags 等
§
【Deepseek对弈】脚本:G:\Users\Administrator\Desktop\deepseek_adversary.py，技能:deepseek-adversary。API调V4-Pro对弈，收敛即停(1~N轮)。新功能/架构/跨平台/安全方案默认自动对弈，简单bug/配置不用。每次几分钱。
§
【鲁班记忆能力】Claude Code(鲁班)有自己的记忆文件 CLAUDE.md，不是零记忆。V5.0共享记忆的目标不是"从零加记忆"，而是"让鲁班能访问Hermes的记忆"。agent_name=cloud 对应鲁班。