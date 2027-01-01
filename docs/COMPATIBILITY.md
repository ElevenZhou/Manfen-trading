# 兼容与架构决策
|历史成果|V1.2接入点|验收与限制|
|---|---|---|
|DataGateway V1.0 contracts.py Query/Evidence/License/OfflineGateway|manfen/data.py 每个已筛选观测实际通过 authorize→fetch→validate→render|16项原有测试；合成数据 ONLY / INTERNAL_RESEARCH。历史日期精度保守设为UTC当天最后微秒，不假设真实披露时钟。输出有规范化记录、原始行及SHA；所有事实使用固定fixture。原数据网关不许可商业展示、训练或导出。这里输出是模拟演练本地产物。|
|Research Engine v0.1 engine.data/compute/research/evidence|适配后的 snapshot 输入 make_report，使用原有 DCF/WACC/EV/comps、多情景、敏感性、verify_artifact|38项原有测试；MD/JSON、13章节，报告计算回执绑定输入与代码哈希。保留FinRobot LICENSE、NOTICE及上游引用。没有调用真实LLM。|
|V1.1 spec/skills/agent_os|manfen/runtime.py 供六个规则角色运行、受限工具；manfen/risk.py / oms.py 独立重构|22项原测试；新状态持久化、事务并发控制、预审检查、授权哈希、账本对账；同一模拟账户。|
|V1.1 source-lock.json|evidence/source-lock.json 和 legacy/v11/evidence/source-lock.json 保留原貌|8仓库93记录，未重新抓取或更改 commit；前期报告若版本字段不一致，按已锁定源码为准，不据此宣称新版本。|
|App BFF|manfen/api.py create_app(path,tokens)|内存ASGI测试；三种token scope，禁止直接从research/Agent审批执行；没有部署或公网鉴权验收。|
## 流程
Gateway → normalized evidence → legacy deterministic model → bounded 6 mock roles → verify & render → immutable local ReportStore.
与报告严格隔离的模拟演练：propose → risk → AWAITING_HUMAN → GRANTED → risk recheck → SQLite atomic fill → reconciliation. 研究输出没有下单指令；paper_user / paper_executor 独立作用域。
## ADR
- 使用已有两个旧包实际运行，而不是只设计接口；保持文件与许可证不变。
- Python 3.12 + SQLite 和 FastAPI（内存适配）用于最小实现，非 Postgres/分布式系统。
- 旧 fixture 可用性仅到日，按 UTC 日末处理；合成交易 tape 独立，绑定固定报价哈希。
- 要求明确的模拟确认；CLI --confirm-demo 是显式演练确认；API 布尔确认不等同于生产认证或真实人签名，服务注入本地 token 不可用于生产。
- 原有财务计算输出为 float；模拟订单使用 Decimal 美分，禁止 NaN/超额数量及卖空。
