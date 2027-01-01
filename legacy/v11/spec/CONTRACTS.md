# 研发契约 v1.1
通用 envelope: schema_version, trace_id, tenant_id, run_id, as_of UTC ISO8601, status(OK/UNAVAILABLE/BLOCKED/REVIEW), errors[{code,retriable}], payload, provenance[]。时间 UTC，展示 America/New_York；金额 decimal string+currency，百分比为小数；null不等于0。
| 对象 | 必填字段与约束 |
|---|---|
| Observation | evidence_id, security_id, provider, dataset, observed_at, available_at, retrieved_at, revision, units, value/null, currency, license_ref, sha256；observed_at≤available_at≤as_of；仅fixture |
| Claim | claim_id, type(FACT/FORECAST/OPINION), narrative, evidence_ids, compute_receipt_id, as_of, uncertainty, reviewer；无证据不出FACT |
| ComputeReceipt | formula_id, version, code_sha, input_hash, seed, assumptions[{field,value,source}], output, unit, warnings, status |
| Forecast | model_id, model_version, security_id, origin, horizon_start/end, target, quantiles, probabilities, train_cutoff, baseline, calibration_id, outcome_status；只评估成熟标签 |
| StrategyRun | run_id, strategy_hash, snapshot_hash, seed, calendar_version, train/validation/OOS intervals, costs, benchmark, fills, nav, metrics, warnings |
| OrderIntent | account_id=paper:demo, security_id=DEMO, side BUY/SELL, quantity positive integer, limit_price decimal, quote_id/time, evidence_ids, request_id, risk_policy_version |
| ApprovalGrant | intent_hash, account_id, nonce, issued_at, expires_at, approved_by, policy_version, signature；单次、不可改、最长60s（示例） |
| Fill | fill_id, order_id, price, qty, fee, timestamp, source=fixture, simulation=true |
| LedgerEvent | seq, event_type, prev_hash, payload_hash/hash, actor, at, tenant, idempotency_key |
| Reconcile | cutoff, ledger_cash, simulated_cash, position_diff, cash_diff, status, halt_reason |
## MCP/工具边界（未启动服务）
只读：data.pit_read / evidence.get / portfolio.snapshot / research.get；计算：compute.dcf / compute.metrics / forecast.evaluate / backtest.run；提议：order.propose（只写待审）。human.approve 和 paper.execute 不暴露给LLM/MCP，由模拟用户BFF/独立服务调用。所有工具严格schema、拒绝未知字段、尺寸/权限/超时/分页/审计/错误码；禁止shell、任意代码执行、远程MCP、动态新增工具。本参考代码为缩减模型，不是完整契约。
## API（拟实现）
POST /v1/research/runs; GET /v1/runs/{id}; GET /v1/reports/{id}; POST /v1/backtests; GET /v1/portfolio; POST /v1/paper/intents; POST /v1/paper/intents/{id}/approve; POST /v1/paper/intents/{id}/execute (service only); GET /v1/audit/{trace_id}; POST /v1/paper/halt。409 duplicate/invalid transition，422 invalid data，403 scope/paper boundary。鉴权隔离服务端强制。
