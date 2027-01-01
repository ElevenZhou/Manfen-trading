# Codex 实施及验收
| 任务 | 交付与门禁 |
|---|---|
| P0-01 | 读现有 DataGateway/Research Engine、ADR/迁移表；不覆盖，fixture契约测试 |
| P0-02 | evidence/PIT schema+adapter；未来/延迟/修订数据无泄漏，缺值≠0 |
| P0-03 | 权限、runtime mock、6 agent schema；注入不能提权，并发/轮数/预算、失败重放 |
| P0-04 | valuation compute+claim validator；手算金标、WACC单调、无效终值、单位来源 |
| P0-05 | portfolio/risk/paper OMS；现金/集中度、价格、权限、原子幂等、过期/篡改/并发、重启恢复、对账停止 |
| P1-06 | 历史重放实验室；next-open、费用、OOS、滑点、退市/分拆/时区 |
| P1-07 | forecast registry/evaluation；成熟标签、基准、区间覆盖与校准 |
| P1-08 | report engine + APP BFF；每数字可追溯、独立反证、REVIEW、模拟标识 |
| P1-09 | tool gateway + MCP内存传输；schema、scope、无审批/执行工具、限速、注入与越权 |
| P2-10 | 持久任务/故障注入；CI无密钥、断电恢复、日志、双人验收 |
各任务默认未完成；本包仅提供 P0-02/04/05 与部分 P1-06 的最小参考和22测试，不等于生产验收。每项必须有 test artifact、commit、reviewer。当前 Python audit hook 非OS网络沙箱；生产须隔离容器出口。不宣称真实收益、实际Agent成功率、实时行情、券商连接、完整MCP、全套上游回归、生产一致性、监管合规或商业行情再分发许可。
