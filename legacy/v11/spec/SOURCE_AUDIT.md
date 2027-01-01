# 美股 AI Trading Agent OS V1.1 第二阶段源码调查与研发建议
2026-12-30｜固定快照、模拟研发｜基线：已完整读取 V1.0 报告 398 行及 JSON 证据库 1592 行。
## 结论
本轮聚焦指定8项目；93份固定提交文件（包括8份README、8份根LICENSE）成功读取。四项上游子模块运行通过，四项目仅静态；独立参考22项测试通过。不能据此宣称任何一套全栈系统已通过验收。优先采用 FinRobot 的计算与报告门禁思想、Vibe 的验证/运行卡/对账、LangAlpha 的授权状态机、TradingAgents 的 runtime/skills、Claude Skills 的可维护工作流、QuantDinger 的权限与接口、RD-Agent 的受控研发循环、AI Hedge Fund 的数据协议和账户模拟。禁止整体搬运，构建独立平台。
## 八项目固定版本与结论
|项目|固定源码|根许可证|可借鉴模块|验证级别|
|---|---|---|---|---|
|Vibe-Trading|[e3cc15a](https://github.com/HKUDS/Vibe-Trading/tree/e3cc15a0ad9f6f67dceba9d36f0fafbbd9f293e8) Skill 0.1.21|MIT|运行卡、统计验证、对账、MCP policy|抽样运行|
|FinRobot V2|[6b1a4f7](https://github.com/AI4Finance-Foundation/FinRobot/tree/6b1a4f7588b9ce32aecd4bdd454f9d73c6b9b44e) Desktop 0.1.0|Apache-2.0|DCF、估值综合、数字门禁、审计测试|抽样运行|
|TradingAgents|[d25ed95](https://github.com/TauricResearch/TradingAgents/tree/d25ed9596a620534371509bad36966af32d732e0) 1.0.4|Apache-2.0|TS runtime、委派、会话、技能解析|静态|
|LangAlpha|[84f0759](https://github.com/ginlix-ai/LangAlpha/tree/84f07596b820a5d0a40291c27217db9288bb8e58) commit|Apache-2.0|OrderFrame、授权、尝试账本|静态|
|RD-Agent|[484776c](https://github.com/microsoft/RD-Agent/tree/484776c211e4fbbeef03e0ec00d6bbee7362a4f4) 1.0.0|MIT|FactorRDLoop、假设实验、因子IC|静态|
|QuantDinger|[177b4e7](https://github.com/OpenByteInc/QuantDinger/tree/177b4e7dbc7555a24bdcba23539201aceb80ca7c) Agent API 1.0.0（非仓库版本）|Apache-2.0|scope、token、限速、OpenAPI、MCP|静态|
|Claude Trading Skills|[bb99b25](https://github.com/tradermonty/claude-trading-skills/tree/bb99b25cc901c7cdfbe4e4b42fd1929903c86119) commit|MIT|技能索引、工作流、人工选择、决策记忆|抽样运行|
|AI Hedge Fund|[4b9a91e](https://github.com/virattt/ai-hedge-fund/tree/4b9a91e472baa05fe7c6fed0804fee8370b2fdb0) commit|MIT|DataClient、SimBroker、组合回放、交易成本|抽样运行|
说明：完整 SHA、细分文件链接与 blob SHA 见 source-lock.json。版本字段未从发布页证实的仅标 commit。V1 的维护/star快照不当作今天重新核验的数字；本阶段没有重新采样Stars。根许可证不是子目录、依赖、数据、模型许可结论。
## 源码逐项目审计
### 1 Vibe-Trading — P0验证服务 / P1回测
agent/SKILL.md 与 desk/roles/strategy_backtest.yaml 给出角色、输出约束；agent/mcp_server.py 的 _ToolPolicyMiddleware 控制 tool 列表和调用；不应仅靠提示词。data_gateway/README 体现供应商接入分层（具体 provider 凭据/数据权利未验）。backtest/run_card.py 固化运行参数、内容哈希、来源；validation.py 有 bootstrap_sharpe_ci、monte_carlo_test、walk_forward_analysis；live/runtime/reconcile.py 对不一致生成报告及 halt 条件。实际 bootstrap 用虚构权益100~110、seed42重复一致并拒绝零权益；区间宽不代表盈利。Permutation 只检验重排路径，不能证明可交易Alpha；回测交易成本、容量、前视与过拟合仍需自建测试。MCP服务器、完整回测或 live 对账未启动。
### 2 FinRobot V2 — P0报告计算
finrobot_desktop/finrobot/engine/pipelines/equity_research.py：研究流程；compute/operators/dcf.py, wacc.py：结构化 DCF、灵敏度与反推；models/financial.py：Pydantic 财务输入与校验；valuation_synthesis.py 与 valuation_aggregator.py：综合、canonical thesis、方法差异；valuation_thresholds.py：估值极端偏离的 REVIEW 分支；routes/valuation.py 聚合服务；tests/unit/test_dcf.py 与 tests/audit/test_dcf_red_lines.py 手算、单调、非法值、防硬编码与来源审计。使用虚构财务输入，WACC .09 和 .12 的每股估值分别约19.0673和12.8661，仅数值单调验证。源头财报/市场数据、原完整测试、UI、一整份报告不验证。不能盲用上游默认阈值：跨行业、周期、资本结构不同；自建行业适配和 REVIEW。
### 3 TradingAgents — P0 runtime
1.0.4 固定源码是 TypeScript 架构；src/engine/delegation.ts TurnRuntime/Semaphore、engine.ts Engine/EventQueue、session.ts Session；src/agents/skill-file.ts parseSkill。旧版 Python 牛熊图不可直接当成新 pin 的代码，0.7.x 未固定故只作背景参考。可复用会话事件、任务委派限流、技能文件解析设计；注意模型递归、成本、Prompt注入、工具调用不可赋予资金权限。当前未验证安装、运行、模型、数据源、回测、MCP、执行，均非上线依据。
### 4 LangAlpha — P0授权治理
src/packs/finance/order_governance.py定义Proposed/ExecutionGrant/Refusal/OrderLedger协议；order_frames.py 的 authorize_order_frame 等规范账户与授权；src/server/services/cli_approvals.py、egress/order_ledger.py、finance/database/order_history.py 处理审批与尝试记录。可借鉴不可绕过的执行许可、确认绑定、持久审计。需防止本地无认证入口/错误账号/重放、审批后条件漂移、服务间身份冒充；V1.1审批、执行分离并全部模拟。数据库/MCP/券商全链、数据源及模型均未验证。
### 5 RD-Agent — P1因子研发
rdagent/app/qlib_rd_loop/factor.py FactorRDLoop；scenarios/qlib/proposal/factor_proposal.py QlibFactorHypothesisGen/2Experiment；developer/factor_coder.py、factor_runner.py 的IC、去重、实验迭代。适合因子研究，不是面向散户发单的Agent OS。依赖Qlib、数据、模型/执行环境，未离线运行；禁止任意Agent生成代码进入主程序，沙箱、固定特征时间、冻结OOS和多重检验、预算限额必须自建。因子IC不等于净交易收益。
### 6 QuantDinger — P0工具协议 / P1平台
backend_api_python/app/utils/agent_auth.py：parse_scopes、list_matches、token hash、权限、rate limit、幂等预留、paper_only；admin.py token发行和撤销；docs/agent/agent-openapi.json 实际解析76个path、86个HTTP操作（不等于MCP工具数量，README宣称80工具未逐项核验）；MCP README、LIVE_TRADING_SAFETY.md 和架构说明。借鉴 OpenAPI、scope、凭证治理、审计；禁止复制 live 路径。未运行 Flask/DB/Redis、MCP或回测。HTTP接口存在不证明授权正确；scope配置错误、宽泛通配符、令牌泄漏、租户越权与幂等并发需测试。
### 7 Claude Trading Skills — P0技能生产线
skills-index.yaml，market-regime-daily.yaml、trade-memory-loop.yaml、strategy-research-pipeline.yaml；signal-postmortem 与 portfolio-manager 的SKILL.md；metadata-and-workflow-schema.md 规定结构。offline quickstart 指向虚构市场场景、人为决定门、manifest哈希和handoff；实际仅运行 scripts/market_regime_decision_diff.py 的 parse_conditions/holds，拒绝重复键与NaN。未运行完整 quickstart（依赖/fixture树未拉齐）；不将 skip 的可选风险项当成通过。没有核验所有技能的数据源、外部MCP或真实交易。
### 8 AI Hedge Fund — P0模拟接口 / P1回放
hedge_fund/data/protocol.py DataClient：空值 vs 基础设施错误；backtesting/fund.py ReplaySchedule、DailyValuation、FundBacktestMetrics、backtest_fund/rebalance_grid；backtesting/research.py 研究回执；run.py 模型/数据/模拟入口；brokers/models.py、costs.py、sim.py。实际虚构买10@10再卖10@12，现金1000→1020，后续超额买入现金可负，这是实测风险。SimBroker支撑可重复简单模拟，但不是硬风控、不模拟部分成交/排队/真实保证金；禁止原样作为账户核心。数据协议及实际真实API、基金策略模型和完整组合回放未运行。
## 验证与决定
真实执行日志：validation/upstream.log 与 reference.log；四项上游抽样、22项最小独立测试。模拟数据，仅合成代码 DEMO，无真实/券商模拟账户、LLM或网络调用。Python进程audit hook限制网络和子进程；非OS隔离。上游完整依赖安装未做，不得声称完整可运行。GitHub code search 429 后用固定路径读取；所有93条已保存路径/提交/blob SHA/函数位置的JSON证据，抓取源文件不是克隆整个仓库。
## 许可与商业决策
MIT：保留版权与许可声明；Apache-2.0：保留许可证、适用NOTICE、标明修改、相关专利条款与商标边界；FinRobot额外读取NOTICE。严格审核每个文件、依赖、模型、数据源与再分发/API条款；本包没有第三方源码，只有独立实现、审计链接和验证脚本。真实行情、新闻和财报商业使用与授权未核查，不得因为根许可证开放而假定可转售。采用设计模式优先，未来复制需逐项合规复审；非法律意见。
## 技术路线
先完成数据证据、计算和报告：这是APP首发核心。然后模拟持仓/风险、状态机和授权；最后才接入预测评估、策略实验和受控MCP。LLM不发单、不算数字、不自授权限。复用清单、契约、角色、任务、验收与最小代码详见随附研发规范库。本次不进行真实交易。
