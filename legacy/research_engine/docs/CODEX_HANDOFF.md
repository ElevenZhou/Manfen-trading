# Codex 研发交接书：盘先知美股 APP / 投研报告引擎
目标：将本包演进为 2026-12-27 AI Trading Agent OS V1.0 的独立研究 API，而不是搬运桌面应用。先做可验证可更新的报告，再扩展其他模块。本轮禁止真实行情/付费模型调用、券商账户、paper/live交易。

## 12/27需求对齐
|模块|原型实际状态|下一步|
|---|---|---|
|报告中心：日/盘中/收盘/行业/个股、财报|DEMO 13章JSON/MD、列表/重放|财报变化、行业与日报、异步任务|
|个股：基本面、技术面、消息面、估值|模拟基本面、报价变化、催化、DCF/comps/敏感性|授权行情/SEC/PIT、技术因子、ETF NAV|
|预测中心|人工 bull/base/bear 情景，无校准时序预测|Forecast registry/settle、issue/horizon/outcome，Brier/MAE/coverage/基线与样本外|
|持仓追踪|用户手填模拟持仓市值/P&L/敞口|持仓快照、事件告警、风险归因；无交易|
|AI投委会/Agent中心|6 mock角色+code judge，多空溯源，ABSTAIN|受限模型、反证审查、任务进度与预算|
|情报/工具|模拟事件、同业、估值|资金/宏观/产业链/财报/X授权情报；来源可信度与验证；自然语言筛选白名单|
|量化实验室|未做|独立事件驱动、样本外、成本、基准、统计验证|
|Agent Trading|隔离、拒绝执行|单独批准 Risk/Approval/OMS；禁止自动开启 paper/live|

## 顺序开发任务
|ID|交付物|验收|
|---|---|---|
|R0-01|目标环境 clean install、完整锁/SBOM、校对 source blob SHA|许可与NOTICE证据、环境可复现|
|R0-02|CI Linux/Windows Python3.12、Docker build/smoke|现有38 tests+真实 HTTP smoke、镜像非root与回环端口|
|R1-01|纯 ASGI 流式 size cap、统一安全头|无配置/错token/跨租户/Origin/chunked/URL token均验证|
|R1-02|ReportJob 持久异步、deadline、cancel、预算和失败检查点|202+run_id；重启恢复；幂等；失败记录|
|R1-03|PIT EvidenceBundle、UTC时间与交易日历、event/published/available/ingested_at、raw hash/license scope|模拟修订、时区、混币、口径、缺失冲突、future leakage|
|R1-04|估值叶子：FCFF bridge、行业DDM/金融股、同业筛选、ETF NAV（mock）|手算/property、异常分母、终值/权益桥、数字DAG|
|R1-05|AgentRunner，先 mock 后可选受限 LLM（需批准）|typed Claim，禁止自由数值、提示注入/未知ID/语义反证/超时/预算失败|
|R1-06|报告模板/section DTO、增量对比、版本存储、图表|13章兼容；数字、公式与来源可点，历史工件兼容|
|R2-01|Forecast登记/结算/评分（合成）|先登记，晚到结果，Brier/校准/基线，不得后改|
|R2-02|组合/自选快照、thesis trigger（合成）|权益/现金守恒、事件去重、租户隔离，仍无交易|
|R3-01|OIDC/BFF、私网、Postgres RLS、durable task、签名审计|JWT issuer/audience/expiry、CSRF、撤销、备份恢复、安全测试|
|R4|真实数据授权评审与模型PoC|另获用户批准，实际账户及策略交易另立项目|

12/27初始6个产品LLM角色是协调、基本面、事件、技术量化、反证、组合。现有 FinRobot-style mock 是 data/analysis/modeling/bull/bear/report；固定编排器协调、计算核提供技术估值、judge代码反证聚合、持仓 preview 工具。未来再收敛到产品角色，不能声称已实现6个真实LLM角色。
数学层不用LLM；研究层不能访问执行层；MCP后续只读白名单；模型不得修改自身权限。发布门禁：关键字段/证据完整、确定性数值DAG、错误显式、不可证结论降级、as_of 固定。同步、SQLite、单fixture、day-level PIT 是最小复现选择。生产化用 durable queue、Postgres/Object Store/Redis，异步事件处理。OrderIntent/PortfolioTarget/approval/risk engine 在这个 repo 最多做接口契约设计；不得增加下单路由/券商SDK。

## 交给 Codex 的首条任务
读取 AGENTS.md、README.md、docs/SECURITY.md、docs/REUSE_AND_LICENSE.md、docs/API.md 和本文件。在隔离环境完成 R0-01/02，输出版本、依赖锁与测试证据；再执行 R1-01 核查认证、租户、流式请求及凭证防泄漏。按 R1-02～R1-06 推进，每次提交保存测试、更新 OpenAPI、标注未完成和安全边界。当前仅批准模拟研究，不得真实账户、券商、实际或 paper 交易。如缺依赖/授权，保留 mock 和失败证据，不伪造完成。
