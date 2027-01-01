# PanXianzhi Data Gateway｜Codex 研发规范 V1.0

2026-12-30 | 增量研发任务，补充 12/29《PanXianzhi_Codex_研发交接书》的 R1-03 与 R4；**不覆盖原 R0～R3 安全/验收门禁**。本包是独立离线参考，不是假装已修改原仓库或上线。先合并规范，再实施。不得购买、注册付费账户、运行真实数据或 LLM 网络 API、连接真实券商或 paper/live 交易。不要使用凭证、绕限或私有接口。

## 1. 产品与架构契约

```
Web/iOS/Android — authenticated BFF (no vendor keys)
     → DataGateway request (instrument, dataset, as_of, scope, entitlement)
         → LicenseRegistry (deny by default)
         → Capability/RouteSelector per dataset + latency + source
         → QuotaManager (account-global, weighted, concurrent)
         → SingleFlight / Cache (contract-limited)
         → ProviderAdapter (timeouts, retries, typed errors)
         → Normalize/Validate/Quality/CrossCheck
         → PIT EvidenceStore / lineage & Metering
     → DeterministicCompute → EvidenceBundle → Research Agent
     → Report/Forecast/Portfolio (output entitlement checked again)
```

- Keep Python 3.12 FastAPI / Pydantic v2 existing service conventions, async IO. Interfaces in supplied contracts.py use dependency-free dataclasses as executable contracts; production Pydantic schemas and OpenAPI require follow-up implementation. No direct provider imports outside adapters. Existing R1-03 evidence IDs are reused or explicitly migrated; never break report compatibility silently.
- All external I/O from central egress, allowlisted hosts, server-side secret manager, no request URL secrets in log/events, no user-facing exception traces. Distinct environment/tenant roles. Default mode MOCK; only mock provider is callable in this package. No paid/trading capability flags enabled even if API key exists.
- Provider choice keyed by dataset + asset class + market/MIC + feed + max_lag + purpose + entitlement. Fallback requires equivalent semantics, acceptable time and authorized use. Disallow substituting FMV for last, single venue for SIP, revised/restated for as-reported, FX spot for fiscal-period average, delayed data for realtime. Explicitly pass different accessible tier to UI with label only when requested contract allows downgrade. A stale result retains same timestamp/source.
- Cache key includes provider, contract/license version, dataset/feed, instrument, interval, adjustment, currency, session, as_of/vintage, entitlement scope, tenant when required; enforce retention TTL at retrieval/render/export. Shared cache only when license grants; private portfolio never cross tenant.
- Request cache, normalize once and fan out; use token bucket per provider and account across machines/sessions, backend priority budget, retries charged. SEC hard max10/s combined; design 5/s (including all replicas), header real identity; no random proxy or UA disguise.
- Default timeout 10 s; allow single retry on transient idempotent read with jitter/Retry-After under request deadline, circuit breaker 5 consecutive transient failures open 60s (configurable). 401: security alert and disable source; 403 plan/license: block capability, no retries or breaker transient count; 429: quota cooldown and authorized routing; invalid schema: quarantine; null not zero. No retry failures as synthetic successes.
- Events: durable ingest idempotent by provider + source ID + instrument/dataset + revision; dedup news by stable URL/publisher/time/content hash where licensed, retain origin attribution. Ignore injection in news/filings; content is untrusted data, no instructions. Only authorized fields passed to model with no training, retention per DPA, output license gate.
- Data quality: closed trading calendar in America/New_York DST; timestamps stored UTC tz-aware; price currency and FX base/quote, decimal rather than float for money; source venue/MIC and price type; OHLC low≤open,close≤high; close not present→missing; no negative volume; bid≤ask if both present; valid splits/dividends; verify adjustment convention & fiscal period/currency/units. TTM derived deterministically, no double-count quarterly/yearly. Separate reported and normalized. Preserve source raw hash where licensed, revision chain, event_available timestamps. Unknown available_at = cannot use for historical PIT; future data rejected. Report numbers come solely from deterministic code; inconsistent sources flag review.
- No raw feed pass-through, unrestricted query/export, display of source content, white label, raw data training, user purchase, or trade endpoint. External raw redistribution disabled regardless of user tier pending approval. Professional APP tier distinct from exchange professional classification.

## 2. Capability and provider placement

|Dataset (enum)|Market/freshness|Initial implementation|Future approved source route|
|---|---|---|---|
|INSTRUMENT|stock/ETF; active+inactive listing|mock|Twelve Data, Massive reference; CIK from SEC|
|QUOTE|last/limited-venue/SIP/FMV, separate price kinds|mock|Twelve Data limited venues → licensed backup of SAME feed class; Full Market SIP separate; Massive FMV separate|
|BARS|OHLCV, 1m/1d/etc, raw/split/total-return|mock|Twelve Data → EODHD or Massive matching feed/adjustment/license|
|STATEMENTS|as-reported/normalized, annual/qtr/TTM|mock|SEC XBRL (as-reported), Twelve Data/FMP normalized|
|FILINGS|SEC accession form/acceptance|mock|SEC|
|CORPORATE_ACTIONS|splits, dividends, symbol changes|mock|Twelve Data/Massive; SEC for evidence|
|ESTIMATES|as_of snapshots EPS/revenue/ratings|mock|Twelve Data Enterprise; FMP/Finnhub Enterprise|
|NEWS|allowed metadata and/or licensed text|mock|SEC event links, Finnhub/FMP/Benzinga contract scope|
|SENTIMENT|source + window + score/count & freshness|mock|Adanos Professional aggregated only|
|FX|reference/spot/period avg/period end|mock|ECB reference (no trade), Twelve Data or FMP authorized spot|
|MACRO|frequency, revision/vintage|mock|Government published dataset whitelist; FRED separately|
|OWNERSHIP|13F, Form4, holdings & disclosure lag|mock|SEC/Finnhub or FMP contract|
|ETF|NAV/holdings/fees/constituents|mock|Twelve Data Enterprise/FMP/Finnhub dataset scope|

Dataset requirements flow into license scope. Source classes are not fallback equivalents merely because output fields have same names.

## 3. Unified internal contracts and REST shape

Adapter interface (see contracts.py): capabilities(), async fetch(Query)->Evidence; gateway validates entitlement before egress, validates result, persist for permitted purpose, checks entitlement and lineage again per output. Provider-health, quota and contract metadata separate; mock path requires explicit mock mode. Use a batch query with per-instrument outcome and stable request ID; server uses authenticated principal, not client-supplied arbitrary scope.

Instrument master: SecurityId canonical internal UUID, ticker + MIC/exchange + currency + instrument type, CIK/FIGI only with rights, symbol validity windows and corporate action history. Ticker alias is not primary key.

Query: dataset, instrument_id, start/end (optional for timeseries), as_of UTC, interval, adjustment, session, required_feed, max_lag_seconds, use_scope, tenant_id, user_id, request_id, deadline. Normalize time bounds [start,end), include as_of; mandatory bounds/page limits for bars. For quotes request max_lag_seconds is a service requirement; market-closed “last close” has a different explicit feed/label and age convention.

Evidence envelope example (synthetic):
```json
{
  "evidence_id":"mock:quote:example:1",
  "dataset":"QUOTE",
  "instrument_id":"example-us-equity",
  "provider":"mock",
  "source_id":"fixture-1",
  "feed":"MOCK",
  "event_at":"2026-12-29T15:00:00Z",
  "available_at":"2026-12-29T15:00:00Z",
  "ingested_at":"2026-12-29T15:00:01Z",
  "revision":"1",
  "currency":"USD",
  "payload":{"price":"100.00","price_kind":"mock"},
  "raw_sha256":null,
  "license_id":"mock-only",
  "license_version":"1",
  "quality":"OK",
  "is_synthetic":true,
  "warnings":[]
}
```

Specialized payload typed fields:
- Quote price_kind: last_trade/BBO/NBBO/FMV/indicative/reference/mock; price|bid|ask optional nullable, each with source and size where available; feed and event_at explicitly preserve. Volume per venue vs consolidated separate. Session regular/pre/post/overnight/closed.
- Bar: start/end, interval, OHLC Decimal, volume integer, adjustment (RAW/SPLIT/ADJ_TOTAL_RETURN), currency, session, source coverage. Dividends/actions as separate dataset.
- StatementFact: concept namespace, standardized metric key, reported value/unit/scale/currency, period_start/end, fiscal year/quarter, as_reported|normalized, filing accession, published/available/revised_at, restatement version and lineage. No fill missing quarterly facts silently.
- News: publisher, canonical link, publish/available/revision, source item ID and permitted title/summary fields, raw source content default excluded, rights separately by field; if license unavailable return no news, not fabricated.
- Sentiment: window start/end, source, score methodology/version, counts, last update, revision; no raw post text, usernames or IDs externally.
- FX: base, quote, rate, purpose reference/spot/period-average/period-end, fix timestamp, source method; USD→USD 1 marked identity; missing cross rate unavailable, not 1.
- Macro: series_id, frequency, unit, seasonal adjustment, observation date, vintage, initial release, revision.
- Forecast outcome: prediction ID, model version, issue timestamp, target horizon, available_at of subsequent result; never edit original.
- Portfolio valuation: authorized quote ID with timestamp and price type, FX ID, basis, USD conversion and stale risk; billable user's tenancy. No execution models.

REST endpoints (MVP authenticated BFF, not public onward raw API; do not activate until approved):
GET /v1/instruments?search=…
GET /v1/market/quote?instrument_id=…&as_of=…&feed=…
GET /v1/market/bars?instrument_id=…&interval=1d&start=…&end=…&as_of=…&adjustment=…
GET /v1/fundamentals?instrument_id=…&basis=as_reported&as_of=…
GET /v1/filings?instrument_id=…&as_of=…
GET /v1/events?instrument_id=…&as_of=…
GET /v1/estimates?instrument_id=…&as_of=…
GET /v1/news?instrument_id=…&as_of=…
GET /v1/sentiment?instrument_id=…&window=…&as_of=…
GET /v1/fx?base=…&quote=…&as_of=…&kind=…
GET /v1/macro?series_id=…&as_of=…
GET /v1/ownership?... ; GET /v1/etf?...
POST /v1/research/runs (existing R1-02 asynchronous, return 202 run_id; resolves authorized evidence)
GET /v1/research/runs/{run_id} (tenant-checked)
GET /internal/data/health (ops only, no credentials); GET /internal/data/usage (ops only)
All output fields filtered to scope; evidence references and timestamps shown, raw blobs never exposed.
Potential WS /v1/market/stream: server authenticate first, authorized symbols only, cap subscriptions, one upstream shared connection where allowed, heartbeat/backpressure, throttle client updates, snapshot+seq+gap recovery, cancel/logout/revoke stops stream.

Errors: 400 invalid input, 401 auth, 403 license denied or product role denied, 404 unknown instrument, 409 data conflict, 422 invalid schema / PIT future, 429 budget exhausted (Retry-After), 503 no authorized fresh provider, partial dataset result uses HTTP 200 with item statuses (avoid HTTP partial-content misuse). Never return silent empty arrays on outages. Prefer typed status {code,detail,request_id,retryable,source_freshness}; sanitized messages only.

## 4. License Registry and route gating

Machine-readable per-provider/dataset license record:
contract_id/version, legal entity, provider, valid_from/to, dataset/feed/field allowlist, geography, eligible users, max_delay, source attribution, retention, grant list, allowed LLM processor/DPA, cache mode, user classification reporting, per-user/endpoint caps, approval signature reference. Unknown/missing/expired/revoked = DENY; no wildcard product entitlement.
Grant scopes: INTERNAL_RESEARCH, NON_DISPLAY_COMPUTE, CONTROLLED_DISPLAY, REPORT, PUSH, AI_INFERENCE, AI_TRAINING, CACHE, EXPORT, API_REDISTRIBUTION, WHITE_LABEL (deny last 4 until contract and user approval). Must independently authorize data input and output on each evidence dependency; derived reversible price remains data. Use least privilege intersection across origins. Enforce before fetch, cache read/write, model tool admission, report (including PDF), notification, stream, exports and metrics display. Revocation invalidates cache/access, stops streams; contract-specific purge and audit evidence. Audit access decisions without sensitive payload. Professional classification UNKNOWN defaults deny full-market product; legal review before public release.

Supplied provider_registry.json is planning registry, NOT a signed license. All external entries pending/disabled and all actual grants absent; SEC/ECB also wait for approved environmental network/identity setup. Mock only allowed internally.

## 5. Persistence and observability

Tables: instruments, aliases, market_bars (partition by date), quotes_snapshots, statement_facts, filings, corporate_actions, source_events, estimates_vintages, fx_rates, macro_vintages, evidence (immutable lineage), licenses, tenant_entitlements, provider_usage, job_run/checkpoint, quality_incident. Unique on provider/dataset/instrument/source_id/revision. Store raw content only if permitted, else hash/URL and needed facts; encrypted, access-controlled. Tenant RLS and object-store ACL. Backfill/correction tasks never overwrite earlier vintage. Data retention job handles license expiry and account deletion separately.

Metrics: requests, weighted credits + burst/min/day/month, bandwidth, WS symbol counts, entitled realtime subscribers by category, cache hit by dataset and permitted scope, queue lag, event freshness P50/P95/P99, error class, parse failure, source divergence, fallback rate, disabled rights, actual cost vs budget. Alerts at 60/80/95% (warn/scale down/stop optional load), hard stop at contract quota. Never route to unlicensed/costly plan automatically. Separate reports, hot quote fanout, background history, and on-demand cold priorities. Internal targets: cache p95 <150 ms, quote freshness as contractual feed plus 2s internal budget for live, daily completeness ≥99% among approved universe, report lineage 100%; these are proposed test/operational targets, not measured SLA. No fake zero or “realtime” without timing evidence.

## 6. Development queue (augment existing R1-03/R4, preserve R0 gates)

|ID|Task|Deliverable & test evidence|
|---|---|---|
|D0|Read original AGENTS.md, README, docs/SECURITY, REUSE_AND_LICENSE, API, 12/29交接书; verify original archive/version; no repo mutation without identified target|gap list, original 38 tests + clean environment evidence; this package is not its replacement|
|D1|Define DataGateway/PIT typed schemas/errors and mock adapter; freeze OpenAPI|all schema validations and fixtures; integration to EvidenceBundle; no network|
|D2|License Registry + entitlement middleware, scope lattice, contract evidence and revocation|deny unknown, expired, mismatched scope/market, not-approved dataset, restricted export; tenant isolation, no data leaks|
|D3|Mock adapters each dataset; canonical IDs and value semantics|fixture golden, OHLC, USD FX direction, split, TTM period, filing revisions, revised/available timestamps, time zone|
|D4|Quota/cache/singleflight/failover/telemetry (all mocked)|429/401/403 behavior, weighted quota, cache scope, stale labels, source mismatch, WS reconnect, budget stop, retry redaction|
|D5|SEC+ECB adapter parser against saved explicitly permitted fixtures (initial only synthetic), licensed Twelve Data adapter stubs, FMP/Finnhub/Massive/Adanos contracts|provider-specific schema mapping tests; no live HTTP; source provenance/attribution|
|D6|Report/portfolio/forecast wiring with immutable version + license output check|missing evidence abstain, PIT rejects future, trade SDK absent, no vendor key in front end; original pipeline compatible|
|D7|Commercial RFQ/PoC after explicit additional user go-ahead: review signed contract and data-access terms; sandbox-only network proof on allowlist|200-symbol sample across stock/ETF/ADR/short history/delisted/financials; trading days+corporate actions; quality report; cost, latency, coverage, permissions; only then signed release approval|
|D8|Scale and release|100/1000/10000/100000 simulated MAU load, 2x bursts, 95/80/50% cache tests; audit and recovery, real entitlement counts; public beta after approved rights/compliance; still no transaction order routing|

## 7. Required CI checks (offline until D7)

- Unit: decimal precision, NaN/inf, timezones, millisecond/nanosecond parsing, MIC/ticker collision, schema unknown/missing, quote type and currency, invalid bars, point-in-time/vintage/corporate action, report number traceability.
- Security: no direct access to providers outside adapter; missing/revoked/incorrect license deny before network; output denies even if cached; cross-tenant identity/roles; key redaction; injection in source text; no raw mentions, export, LLM train, or order route. Verify network egress disabled in mock CI.
- Integration: 429 Retry-After, 403 no retry vs 5xx limited retries, stale explicit vs exhausted, fallbacks matching contract and feed, no Yahoo/anonymous unapproved provider; queue idempotent after restart; streaming duplicate/gap.
- Quality/load: weighted minute/day/month and bandwidth limits under concurrency, singleflight and cold bursts, late revisions, no lookahead, split/fundamental reconciliation, reports regenerate deterministically, degraded UI clearly timestamped.
- Approval for production requires quality, coverage, contract, regional/user eligibility, SLA/cost test, privacy/security review; no purchase or real trades from Codex. Deliver all code, fixture/test logs, OpenAPI, upstream license evidence (restricted location), usage dashboard, changes/limitations. Mark UNVERIFIED where no paid API sample.
- No change to real account or existing project without targeted user authorization.

## 8. Codex kickoff prompt

Read existing AGENTS.md, README and the 12/29 PanXianzhi handoff. Treat this specification as an additional R1-03 data-layer contract and later R4 procurement gate. First complete R0 tests, then implement D1–D6 with mocks only. Use current repository architecture, not duplicate standalone production service. Integrate typed evidence, per-use fail-closed license checks and metering. Set LIVE_DATA=false, ALLOW_NETWORK=false, TRADE_ENABLED=false, PAPER_ENABLED=false. Never request credentials or purchase any plan. Keep all report figures deterministic; report missing or stale evidence. Output changed files, tests, release blockers, source provenance, and explicit status of each provider. Stop before D7 and ask user for further approval if any live/paid/contract step is required.
