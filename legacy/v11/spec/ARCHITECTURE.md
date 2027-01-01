# 架构设计
延续 V1.0 八部门、32逻辑角色、首发六个LLM角色、隔离数据网关及模拟OMS。本版固定源码与契约；不是替换现有 PanXianzhi Research Engine / DataGateway（其已有ZIP未读入本阶段，兼容性需在P0实施验证）。
## 服务层
1. APP/BFF：报告、预测、个股、持仓、观察列表、模拟订单与审计；租户隔离。
2. Orchestrator：有向状态机、任务期限、递归和并发上限、结构化事件、幂等任务键；可暂停恢复重放；Agent不能直接读写DB。
3. DataGateway：规范 security_id/venue/currency/timezone，价格、财报、公告、新闻、宏观、组合快照；fixture adapter 首发，商业数据许可另行审核。
4. Evidence store：raw immutable、content hash、available_at、retrieved_at、revision、source、license；PIT查询；数字映射 claim/evidence/compute receipt。
5. Compute：财报标准化、DCF/敏感性、同业、预测校准、风险指标；隔离可重放进程；LLM不得生成或覆盖数值。
6. Strategy Lab：受限策略DSL，时间切割、滚动OOS、基准、费用/滑点、复权/退市/幸存偏差审计；研究不得自动执行。
7. Portfolio/Risk：独立账户状态、现金与敞口、陈旧行情、交易时段、集中度、重复请求；估值异常 REVIEW；无法核实 BLOCKED。
8. Approval + Paper OMS：单次签名nonce、到期、意图哈希、账号、报价版本、执行前重查、事务唯一键与outbox、模拟撮合、账本和对账，kill switch；无live adapter。
9. Audit/Eval：版本、输入输出和种子、LLM成本时延、拒绝率、预测校准、报告事实准确性；日志不记录凭据。
## 六个LLM工作角色
Research Lead（计划汇总）、Fundamental（财报与估值解释）、Market/News（事件与技术）、Bull、Bear（独立证据反驳）、Portfolio Narrator（持仓解释与候选）。计算、风险、执行、审批为非LLM服务。
32逻辑角色（非32个模型）：数据四项（接入、PIT、质检、许可）；研究四项（计划、基本面、新闻、技术）；估值四项（DCF、comps、估值聚合、报告校验）；预测四项（特征、基准、校准、评估）；策略四项（假设、因子、回测、OOS）；组合四项（配置、持仓、现金、风险）；治理四项（审批、OMS、成交、对账）；运营四项（调度、审计、成本、测试）。
## 工作流
RECEIVED → DATA_READY → RESEARCH → COMPUTED → BULL_BEAR_REVIEW → CLAIM_VALIDATED → REPORT_READY。
候选单：PROPOSED → RISK_CHECKED → AWAITING_HUMAN → GRANTED → RECHECK → FILLED/REJECTED → RECONCILED；超时/缺失/不一致 → BLOCKED/HALTED。
策略：HYPOTHESIS → FREEZE_DATA → TRAIN → VALIDATE → OOS → REPORT → HUMAN_REVIEW；不生成订单。
## 工程
首期Python3.12、后续Postgres、不可变对象存储和任务队列；MCP只做工具适配，业务契约JSON schema/OpenAPI。Mock进程内锁不是分布式保障；生产实现必须事务+unique nonce+request_id+outbox、owner/account隔离。真实日历/DST、公司行为、tick size、结算、延迟、部分成交/撤单均未实现。
