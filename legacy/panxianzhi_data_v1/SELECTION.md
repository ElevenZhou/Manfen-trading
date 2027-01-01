# 盘先知 PanXianzhi｜美股 APP 商业数据源选型与成本测算 V1.0

**核查日期：2026-12-30（北京时间）｜决策状态：条件选型，合同待核验｜币种：USD/月，税前**

关联项目：2026-12-29《PanXianzhi_Codex_研发交接书》、2026-12-27 AI Trading Agent OS V1.0、FinRobot Desktop V2。目标是独立的 SaaS 研究数据层，不是将 FinRobot 桌面端直接上线。本轮没有订阅、付款、申请 API key、访问真实交易账户、调用付费 API 或发送询价。公开网页的价格不等于供应商针对本项目的报价；不代表数据已经获得授权。本文不是律师的正式法律意见。

## 1. 决策摘要

- **开发 MVP（现在）：** Mock/合成数据，先实现数据路由、PIT、可追溯报告、授权策略、用量预算；SEC EDGAR 与 ECB/Fed 官方数据适配器设计为待批准网络模式。沿用 12/29 的模拟运行门禁。
- **商业 MVP（合同确认后）：** Twelve Data Venture 为行情与标准财务首选，SEC EDGAR 做原始财报/公告/持仓披露证据；ECB 参考汇率；自算技术指标/估值；不依靠 Yahoo。只做网页/App 受控展示和研究报告，禁止下载原始批量数据。可先覆盖 100–300 热门股票（ETF 行情另确认覆盖），全市场历史目录按许可补全。流式报价明确为有限交易场所覆盖，非全市场 SIP。
- **商业运营：** 根据吞吐升级 Venture 或 Enterprise；Adanos Professional 做聚合情绪；若标准化财务、分析师预期、电话会文本、新闻不够，FMP Enterprise 与 Finnhub Enterprise 竞价。避免重复采购重叠数据。SEC 对照和授权相容的异源校验是强制项。
- **专业版：** Twelve Data Enterprise 作分析师预期/ETF/持股；Massive Stocks Business 为历史数据、FMV、独立行情路径候选，真实全市场实时成交和 NBBO 需新增 Full Market 扩展、交易所审查和费用。没有真实行情时不得包装为全市场交易级报价。期权、L2、逐笔历史、券商执行均属后续独立评审。
- **首选谈判顺序：** Twelve Data（公开商务价清楚）→ FMP（标准财务/报表/事件）→ Finnhub（全量估计与新闻）→ Massive（高质量市场数据）→ Adanos（差异化情绪）→ EODHD（批量历史备选）→ Benzinga（新闻专项）。
- 不能用 GitHub Apache 2.0 权利推导出任何第三方数据权利，也不能借用户个人套餐或降级源绕过商用展示授权。

## 2. FinRobot V2：七个 Provider 究竟是什么？

官方 README [S1] 说明七个适配器有公共接口、健康状态、缓存、批量报价、SEC 持仓同步和输入校验；它不是一份商业数据许可证，也不是七家独立、全覆盖的商业供应商。另通过 GitHub 读取了 providers 目录并抽查 7 个文件的开头（新闻与 FX 各读到约 200 行），得到以下具体来源；未做全文件审计、未运行任何真实接口。

|Provider / 源码 blob SHA|FinRobot 实际用途|我们的处理|
|---|---|---|
|yfinance / 9097915537f50b7cdcbc90b91f6bba856389f5ac|Yahoo 行情、历史、财务、新闻|商用禁用；独立个人研究环境亦遵循 Yahoo 条款；生产 mock 或授权源|
|edgar / 6ef71896e262026693030fde32a860876ab1c508|EdgarTools 对 SEC XBRL/申报/持仓缓存封装|保留官方 SEC 证据链，重建可审计映射|
|fmp / 70bebca047f0ee33f56910606cfae6a0c1b18c52|financials、price、quote、news、earnings、transcript、estimates、peer、dividends；当前 stable 路径|Enterprise 合同后启用；不沿用旧 /api/v3|
|finnhub / a944ccd66e0b576f40679b44c7adbb8be7d765e6|源码声明 PRICE/NEWS，财务能力因命名空间/口径被移除|评估正规 Enterprise；若扩展财务另写经验证适配器|
|adanos / eff6a6d5f379749211c47b565c73974a53484ba3|Reddit、X、Polymarket 多源对比|业务上仅聚合情绪；按新官方文档使用 api.adanos.com，不照搬旧 .org 域名|
|news_aggregator / 09abe4720db1da98ee19d08156fa53e1405a70cf|yfinance 新闻 + 可选 Alpha Vantage NEWS_SENTIMENT；并发去重，Yahoo RSS 已在源码说明失效|聚合层保留，改 SEC 事实/经过授权的新闻；不复制 Yahoo 或媒体署名全文|
|fx / 4d29ab18f01b8055d281daa29c7916885c3bc5e8|Yahoo spot FX 优先、FMP stable quote 后备，缓存 15 分钟；非历史会计汇率|ECB 参考汇率或获授权 FX；必须支持期间平均/期末/历史 PIT，不能用今日汇率替代历史|

源码目录： https://github.com/AI4Finance-Foundation/FinRobot/tree/master/finrobot_desktop/finrobot/engine/data/providers 。SHA 是本次 GitHub 内容接口返回的文件 blob；不代表已冻结全仓 commit。

## 3. 官方价格、覆盖、额度与授权矩阵

所有价格为页面公开的按月付款基准或明确标注的询价；不同套餐、账户资格、交易所与地理区域可改变价格。未能确认的权利用 UNKNOWN，不作授权推断。

|来源|数据/时效|公开价格及限额|商用与再分发判断|选择|
|---|---|---|---|---|
|SEC EDGAR [S2–S3]|10-K/Q、8-K、Form 4、13F、XBRL 等；披露后一般分钟级，非 SLA；13F 是滞后披露，不是资金实时流|免费；总量 10 请求/秒，跨机器合并; 建议全服务≤5/s，声明真实联系身份|官方 FAQ 允许复用公共申报及政府内容；保留来源、对第三方附图等例外审查|必选；财务原始证据|
|yfinance [S4]|全球 Yahoo 历史行情、财务、新闻、FX；时效依上游、无商业 SLA|免费代码；无可依赖的公开生产额度|文档指向个人使用及 Yahoo 数据权利；禁止商业回退|排除|
|FMP [S5–S6]|股价、30+年财务与估计、事件、ETF、批量、WS；实时覆盖具体 feed 待问|个人 Basic 250/日，Starter $29/300每分，Premium $69/750每分，Ultimate $139/3000每分；企业询价、3000+每分、滚动30天1TB+；个人流量 0.5/20/50/150GB|公开明确展示或再分发要独立 Data Display and Licensing Agreement；不能拿个人价算 SaaS|基本面/估值/财报/新闻专项竞价|
|Finnhub [S7–S8]|全交易所、35+年 OHLC/tick 宣称、基本面、预期、新闻、ETF；全量实时权益细项待问|个人免费 60/分；个人 All-in-One $3500/月按年，行情900/分、财务300/分；企业报价、公开称 unlimited、WS unlimited symbols（须确认吞吐/SLA）|企业页明确商用及再分发权，具体市场/输出/新闻/AI 仍合同化；个人方案不适用|深度数据/新闻/估计备选|
|Adanos [S9–S10]|50k+国际证券范围，Reddit/X/新闻/Polymarket 聚合情绪；Reddit 约每小时收集，无 WS；各源历史不等|Free 250/月，100/分；Hobby $29，25万/月，1000/分；Professional $299，250万/月，1000/分，部分源365天|前两档非商用；Professional 允许 app 集成，禁止未经书面许可向无关第三方暴露原文/逐条 mention 或转售数据流；不承诺第三方原文权|运营差异化模块|
|news_aggregator → Alpha Vantage [S11]|NEWS_SENTIMENT，行情/指标亦可用；原 Yahoo 新闻路径排除|免费 25/日；Premium 无日上限，页面价格未可靠提取；商业与新闻权询价|官方条款默认为个人非商用，商业需书面协议；新闻原文、翻译、摘要、推送另外谈|不作为前期核心|
|fx → ECB [S12]|工作日约欧洲中部 16:00 更新参考汇率；不是成交价|免费，未见固定公开 API 额度；缓存、低频|准确引用 ECB；第三方权利除外；不用于交易成交报价|MVP 估值/换算|
|Twelve Data [S13–S15]|美股、ETF、全球财务、FX、K线；实时源约5%美国成交量，日终/历史全市场；全市场实时另申请|Venture $149/610 API credits/min/500 WS；$299/1597/1500；$499/2584/2500；Enterprise $1099起/10946+/10000+；付费无日上限；端点权重如 time_series 1/标的、income_statement 100/标的|商务套餐允许外部展示但受交易所规则约束；再分发另约，US equities external distribution 附加费 $2400/年起，white label $9600/年起（非默认强制费用，核实用途）；AI 仅为提供服务、不得让AI服务自训|核心首选|
|Massive 原 Polygon.io [S16–S18]|20+年成交/报价历史；Business 基础实时 FMV（估算非成交/BBO）、EOD SIP；全市场实时/15分钟延迟/单交易所扩展单独许可；分钟流|Stocks Business $2499/月、unlimited REST；财报/比率另 $699/月；扩展与企业询价|商业许可路径明确，精确 feed、用户展示、导出、非展示、衍生仍看合同；无交易所基础费用不等于 full-market 无费用|专业版行情、独立后备|
|EODHD [S19–S20]|全包 EOD、历史/盘中/延迟、基本面、新闻、宏观等；部分数据30+年|Internal $499/月、10万加权调用/日、1000请求/分；Enterprise $2499/月、每日不限、1000请求/分，5席位、bulk；WS 未包含需定制；Custom $499起|Internal 是单公司使用，不是用户展示许可；对外、衍生、导出需核定合同|备选历史/批量财务|
|Marketstack [S21]|EOD、IEX 盘中、指标等；15+年部分历史，实时更新不等于全市场|Basic $9.99/1万月调用，Pro $49.99/10万，Business $149.99/50万；超额约 $0.003996/$0.0019996/$0.00119992 每请求|价格页标注 commercial use，未证实终端展示与再分发、价格口径和计费权重细节；不直接上线|低成本备选，需书面核验|
|Benzinga [S22]|新闻、事件、交易相关新闻流，企业数据方案|商业 API 询价；不要用 Benzinga Pro 个人资讯订阅价|每条新闻/媒体/标题、正文、AI 摘要及推送分别约定|新闻专项增购|
|FRED [S23]|宏观/利率/经济时间序列，含第三方数据，日/月/季度等|免费 API key，具体限制可变|逐 series 核查所有权；额外 API 条款有 ML/软件开发训练限制，默认不向 LLM/RAG/训练场景发送，先确认获准范围|宏观可选，优先直接官方源|

注意：商业使用、对外受控展示、原始数据再分发、导出、推送、存档、AI 输入、AI 训练、派生指标、下游 API、品牌去除是不同权利。上表的“商用”并不自动涵盖全部。未有合同/SLA 不将页面的市场范围宣传视为实测性能。

## 4. 功能—数据依赖—分版方案

|产品功能|开发/商业 MVP|运营版|专业版（需合同）|
|---|---|---|---|
|市场/个股|日线、标注覆盖的部分场所实时、公司行动、基本资料|分时、告警、扩展盘前盘后、质量对照|全市场 SIP / NBBO 或明确 FMV；独立历史逐笔可选|
|13章研究报告|SEC + 授权 K 线/基础财务，确定性计算|行业/日/财报增量报告、事件库、审计、更多同业|一致预期、电话会授权内容、持仓/机构追踪|
|预测中心|情景分析与已登记预测（合成/真实需授权）|可复现 PIT、回测、校准与基准|长周期 PIT、深度估计与覆盖率；不得未来泄漏|
|持仓追踪|用户手填、模拟市值风险|授权报价估值、风险归因、通知|多货币、独立报价、专业风险，不直连券商|
|情报|SEC 事件与原文链接|Adanos 聚合情绪、授权新闻标题/链接、宏观|有权的新闻全文/电话会与分析；非必选|
|Agent|白名单只读研究、mock 工具|按权限预计算研究、有限证据输入|高吞吐分析、非展示权限需核验；不开放交易|
|量化|合成样本、公开/获授权日线|退市/公司行动，点时回测|专业历史、数据订正、存档许可、模拟执行限于独立批准|

MVP 不做未授权指数值、交易所商标、全文新闻、原始数据下载、对外数据 API；ETF 行情与构成数据不同授权。专业版名称不是交易所专业用户分类，未完成非专业资格核验不能按非专业费计。付费研究报告/个性化建议可能涉及 SEC/州监管；数据授权与投资顾问业务合规分开评审 [S24]，免责声明不是豁免。

## 5. 可复算成本（数据/基础设施，非正式供应商报价）

假设 MAU（每月活跃用户）100/1000/10000/100000；20% DAU/MAU，22 个美股交易日，常规盘 390 分钟；每 DAU 每日 12 个报价/标的读取，缓存命中 95%。热股票流由服务端共享，一个标的只订阅一次，不按用户倍增。冷报价按 1 credit/标的假设，具体 endpoint 权重须核对；日线增量 1 credit/标的/交易日；三张报表按每标的每周各 100 credits（保守模型，实际逐端点核对），每月四轮，跨20夜×8小时处理。不含初始历史回补；全量补数单独限速、预算和合同。计划常态≤70%配额，峰值冷流量5倍；实时窗口与夜间批任务隔离。Adanos 三源各10标的/批，每交易日7次、22天（按小时级需求），实际每源刷新频率校验。

|MAU|热标的|Twelve Data 档位|月冷请求 credits|月日线 credits|月报表 credits|情绪调用/月|
|---:|---:|---|---:|---:|---:|---:|
|100|100|Venture 149|264|2200|120000|0|
|1000|300|Venture 299|2640|6600|360000|13860|
|10000|1200|Venture 499|26400|26400|1440000|55440|
|100000|5000|Enterprise 1099起|264000|110000|6000000|231000|

计划级成本以公开价格按月付款计。基础设施为我方规划假设（CDN/应用 API/数据库/缓存/队列/监控/存储的初期预算，不是云厂商报价）；备用20%并不是未知许可费的上限。

|MAU|Twelve Data|Adanos|公开数据费小计|估算基础设施|已知项合计|+20%预算储备|每MAU已知项合计|
|---:|---:|---:|---:|---:|---:|---:|---:|
|100|149|0|149|75|224|268.80|2.24|
|1000|299|299|598|200|798|957.60|0.798|
|10000|499|299|798|800|1598|1917.60|0.1598|
|100000|1099|299|1398|3000|4398|5277.60|0.0440|

实际应付 = 表中数据 + 基础设施 + 许可/交易所/非展示/终端费用 + 专项新闻/FMP/Finnhub/指数等报价 + LLM + 存储回补/运维 + 税。所有未报价费用为 UNKNOWN，不是0。初始商业 MVP 149/月是**附条件的供应商基价**，不是有完备新闻、分析师一致预期、全市场实时数据的上线总价。若只买 SEC/ECB 公共数据，数据费可接近0，但仍无授权股票行情，不能冒充完整股票 APP。开发期保持纯 mock，数据订阅费0。

专业组合举例：
- 1万 MAU 若需分析师估计：Twelve Data Enterprise 1099起 + Adanos 299 = 1398/月数据基价；与基础表相比 +600。
- 10万 MAU 专业组合：Enterprise 1099起 + Adanos 299 + Massive 2499 = 3897/月基价，+基础设施3000 = 6897/月，另计算许可费。若单独需要 Massive 财报加购，+699；先验证是否重复采购。
- Twelve Data 公示外部分发 add-on 从2400美元/年（200/月折算）起；是否需要、能否覆盖报告/下载/用户规模须书面核对，勿误当完整授权或默认重复收费。FMP/Finnhub/Benzinga 全部为待询价变量。
- 全市场实时权益敏感性：UTP 2026-10 公开政策中，受控终端实时显示非专业1美元/订户/月，专业24美元/订户/月 [S25]。仅**示例单 UTP**（非 CTA A/B/其他费用，也非我们的正式报价）。假设10% MAU 开通实时，开通者2%为专业用户，平均1.46美元/实时订户，预计 UTP 单项为 14.60 /146 /1460 /14600 美元（100/1000/10000/100000 MAU）。如100000 MAU全部开通，146000/月。实际订户资格、设备、分发形式、cap、供应商代收、交易所和非展示费按批准方案，不重复计费。按月活比例估费，而非按 API 调用。
- 缓存命中从95%下降至80%，冷查询变4倍；下降至50%变10倍，100000 MAU 冷查询由26.4万升至264万/月。峰值冷查询约154→1539 credits/min；不能以月均代替瞬时吞吐。行情/API 缓存许可不允许时关闭共享缓存，必须重新估算。
- 1000 MAU 每月若每人2份报告、每份模型花费假设$0.08，则另$160；10000 同条件$1600；此为灵敏度演示，不是模型官方定价。每份应按输入/输出 token 实测，缓存公共报告且区分用户私有仓位。
- 不追求互联网用户数越多越便宜的虚假结论：时效、终端权益、通知带宽、分析任务与许可随用户数提升，固定价仅在供应商确认对应上限时适用。

附包 cost_model.py 可修改 MAU / 流量 / 基础设施 / 采购档位，输出同口径结果；仅模拟、无网络。

## 6. 商业授权采购门禁（合同必须逐项确认）

1. 数据集及权利链：美股全交易所 vs 单场所/部分场所，实时/延迟/EOD，SIP/last trade/BBO/NBBO/FMV，盘前盘后/夜盘、ETF、退市、历史、指数。提供原始来源与 SIP/交易所许可证。
2. 权利矩阵：内部非展示（Agent、定量计算、模拟、回测）、终端显示（匿名/登记/收费）、用户推送（email/push）、静态报告/PDF、AI 输入与第三方处理、摘要/翻译、派生指标、训练、嵌入向量、下载、客户 API、白标、二次销售逐一明确。否定项保持关闭。
3. 用户与地域：美国/海外、个人/专业资格核验、设备/并发 MAU/DAU/订户计费、审核和报告周期。是否需展示来源声明与商标/延迟标识。
4. 计费：固定费、套餐额度/权重/bandwidth/WS symbol/连接数/限速、超额、扩展、交易所费用、非展示费用、最低合同额、退订后缓存和报告处理、税费。
5. 可靠性：实测代表标的覆盖、财务更正/拆分、历史深度、PIT/vintage、公司行动、晚到与重复、时延分位数、历史修复窗口、版本变更、SLA/支持、可导出离线审计数据。
6. 新闻：标题/链接/片段/全文/图片/电话会/翻译/衍生摘要是否许可；上游媒体的权利和不可再发布内容是什么；条款变更、终止后清除/报告保留。
7. 合同证据：合同 ID/版本/生效/到期/数据集/用途/归属/字段/地域/存留期限/上游报表责任；存到受限 License Registry，不在代码仓放签署文件或密钥。
8. 启用前必须有用户另行批准，采购未获批准不得自动开通、创建付费账号或接受条款。RFQ 可用本节拟定，未发给任何外部人员。

## 7. 技术交付与选择标准

对接 12/29 交接书 R1-03 PIT EvidenceBundle：业务只访问 DataGateway；报告/预测/持仓/Agent 都共用 immutable evidence ID 与数据权限。DB 使用 Postgres（时间序列分区）、Redis（许可允许时）、对象存储（按协议保留）、队列（重试与回补）。按 dataset/用途决策，不按全局 provider 顺位；上游返回 429/5xx 触发有限退避和 breaker，403 plan gate/auth 禁止当成暂时性故障；绝不可切换到未授权 Yahoo。cache 只可在允许范围跨租户共享；用户持仓始终租户隔离。缺失显示 unavailable（不用0伪造）；报价标记事件时刻、来源、口径、延迟、过期与会话；各 provider 的同名字段不自动等价；数据冲突记录 diff 并降级而非偷偷取平均。详细接口、测试、Codex任务和离线参考代码见开发包。

签约前按 **覆盖/质量30%，授权与可用场景30%，成本20%，时效10%，API/维护10%** 做 PoC；授权不合格一票否决。Twelve Data 的公示价格和受控显示路径是当前优点，但没有做生产 API 压测，FMP/Finnhub 的询价/合同/实际样本可能改变主选。不得把主选视为既定采购。

## 8. 官方证据索引（均于2026-12-30核查）

- S1 FinRobot V2 README: https://github.com/AI4Finance-Foundation/FinRobot/blob/master/finrobot_desktop/README.md 及上文 providers 目录。
- S2 SEC Fair Access: https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data
- S3 SEC FAQ（公开申报复用、分钟级可见性）：https://www.sec.gov/about/webmaster-frequently-asked-questions
- S4 yfinance 法务提示：https://ranaroussi.github.io/yfinance/
- S5 FMP Commercial: https://site.financialmodelingprep.com/pricing-plans?planType=commercial
- S6 FMP Personal: https://site.financialmodelingprep.com/pricing-plans?direct=true ; https://site.financialmodelingprep.com/how-to/how-to-create-a-financial-modeling-prep-account
- S7 Finnhub Enterprise: https://finnhub.io/pricing-startups-and-enterprise
- S8 Finnhub Personal: https://www.finnhub.io/pricing
- S9 Adanos 价格/配额/时效：https://adanos.com/pricing ; https://adanos.com/docs/rate-limits ; https://adanos.com/insights/blog/social-media-sentiment-trading-bot/
- S10 Adanos Terms: https://adanos.com/terms （重点 §§5–6, 12）
- S11 Alpha Vantage: https://www.alphavantage.co/premium/ ; https://www.alphavantage.co/terms_of_service/ ; https://www.alphavantage.co/support/
- S12 ECB 参考FX及复用：https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html ; https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html
- S13 Twelve Data 商业价格：https://twelvedata.com/pricing-business
- S14 Twelve Data 美国行情口径：https://support.twelvedata.com/en/articles/9935903-us-stock-market-data
- S15 Twelve Data 权利与 AI：https://support.twelvedata.com/en/articles/18932660-how-you-can-use-the-data
- S16 Massive 价格：https://massive.com/business
- S17 FMV vs real trades：https://massive.com/knowledge-base/article/does-the-business-plan-include-real-time-trades-and-quotes-or-only-fair-market-value
- S18 Massive redistribution：https://massive.com/knowledge-base/article/how-can-i-redistribute-massives-market-data
- S19 EODHD 商用价格：https://eodhd.com/commercial-pricing
- S20 EODHD 商权：https://eodhd.com/help/commercial
- S21 Marketstack：https://marketstack.com/pricing/
- S22 Benzinga 商务新闻 API：https://www.benzinga.com/apis/data-partners/alpha-news-stream
- S23 FRED 条款：https://fred.stlouisfed.org/legal/terms/
- S24 SEC Investment Advisers：https://www.sec.gov/resources-small-businesses/capital-raising-building-blocks/investment-advisers
- S25 UTP Data Policies（2026-10）：https://www.utpplan.com/doc/DataPolicies.pdf ; CTA Vendor Guide：https://www.nyse.com/publicdocs/data/Market_Data_Vendor_Guide.pdf
