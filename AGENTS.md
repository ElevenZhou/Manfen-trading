# Manfen Trading 研发约束
项目版本 V1.2.0。先读 README、docs/ACCEPTANCE_V1.2.md 与 docs/COMPATIBILITY.md；保留 legacy 目录及证据文件，不修改上游冻结参考。
仅 DEMO、paper:demo、fixture-only；无 live 配置，不得连接账户、LLM、真实数据、外部 MCP。禁止让 Agent 取得人工审批/执行 scope；研究报告永远 execution_allowed=false。
所有数字来自确定性计算和证据；未校准情景不是预测；PIT 及 license fail-closed。审批与执行分离，持久 SQLite 原子提交，风险复检，对账异常停止。测试失败必须记录，不可虚报。
Codex 实施顺序：P0-基础适配与测试→P1-完整证据/权限/预测研究与策略实验→P2-耐久任务运行时、数据许可、故障与隔离。严禁生产资金交易；后续只在明确授权的新项目中讨论实盘。提交前运行四套测试；不提交 secrets、.env、db、缓存、私人配置。不得自动安装依赖或运行未经审查上游代码。
