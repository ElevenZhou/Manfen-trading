# API 合同 — v1

Base URL http://127.0.0.1:8000。除静态页面和健康检查外，所有 API 要求 Authorization: Bearer <token>，服务端由 token digest 导出身份；调用方不可自行提交 tenant/subject。不接受 URL token；无交易、设置或密钥查询接口。所有数据为模拟。

|Method|Path|Scope|说明|
|---|---|---|---|
|GET|/health|无|status、mode|
|GET|/|无|静态模拟表单；无敏感数据|
|GET|/v1/openapi.json|read|带 BearerAuth 的 OpenAPI|
|GET|/v1/skills|read|本地 skill manifest|
|POST|/v1/reports|read + run|生成保存，201；同身份+内容哈希返回同一 ID|
|GET|/v1/reports?limit=20|read|当前 tenant、subject 列表，limit 1–100|
|GET|/v1/reports/{id}|read|报告详情、snapshot/evidence/audit，重放一致性检查|
|GET|/v1/reports/{id}/markdown|read|文本报告|
|GET|/v1/reports/{id}/verify|read|重算与哈希核验，valid boolean|
|POST|/v1/portfolio/preview|read + run|临时模拟持仓诊断，不存储或连接账户|

read=research:read，run=research:run。默认不开放 CORS；同源访问。POST JSON 最大 16KiB，单进程每身份每 60 秒最多 20 次。

报告请求：
```json
{"symbol":"DEMO","as_of":"2026-12-27","language":"zh"}
```

返回 {"id":"...","created_at":"...","report":{...}}。ReportArtifact 包含：
- schema_version / engine_version / mode / as_of / symbol / language；
- snapshot、snapshot_id、skills、model_id；
- evidence：fact/assumption/computed，单位、period、available_at、来源 URI、依赖 IDs、operator 版本、hash；
- sections：13 个稳定 section id，标题、说明、evidence_ids、claims；
- agent_outputs/claims：角色、文字、evidence_ids。数字字段由代码计算，正文数字引用由渲染器填充；
- committee：RESEARCH_ONLY、ABSTAIN、反证、execution_allowed=false；
- forecast：人工情景权重，不是校准预测；
- audit：有序事件、prev hash、head hash；artifact_hash、warnings、missing_data。

前端以 evidence id 映射数值；ratio 显示百分比，beta 用 x；USD million 与 USD/share 不可混用。区间与敏感性表使用结构化 value，不解析自然语言。examples/sample-report.json 是实际生成的客户端 fixture。生成时间是持久化时间，as_of 是知识边界。

持仓诊断：
```json
{"as_of":"2026-12-27","holdings":[{"symbol":"DEMO","quantity":10,"average_cost":65}],"cash":200}
```
模拟结果：市值 USD 800，现金 USD 200，未实现盈亏 USD 150，权益敞口 0.8，execution_allowed=false；非用户账户数据。

错误：400 URL 凭证/invalid Host；401 缺/错 token；403 scope 或 Origin；404 未知标的或报告（跨租户/同租户其他 subject 统一 404）；409 报告完整性失败；413 body too large；415 非 JSON POST；422 输入/质量失败；429 限流；500 内部校验失败。边界早退错误不一定附全部安全头，生产网关统一补齐。
docs/openapi.json 由运行的 FastAPI app 生成；动态 value/committee/forecast 仍有开放 schema，P2 细分 DTO。原型 POST 同步返回；生产长任务改 POST 202 + run_id / GET job / cancel 和重试/预算/状态审计。
