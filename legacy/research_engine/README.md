# 盘先知｜Research Engine v0.1（engine contract 1.0.0）
2026-12-29 · Codex 研发交接原型 · SIMULATION_ONLY

独立可运行研究后端，不是完整交易 APP 或 FinRobot Desktop fork。以 2026-12-27《AI_Trading_Agent_OS_V1.0_调研与研发规范.md》§6–7 为准：美股/ETF、报告、个股研究、预测验证、组合/持仓、情报和隔离的 Agent Trading。本包只做 P1 报告核心及 P2 只读演示；所有示例数据、公司、同业、新闻事件、情景概率均为合成数据。不连接真实账户，不执行任何交易。

## 本地运行
Python 3.12（实测 3.12.16），在解压目录中执行：

```bash
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
python scripts/local_demo.py
```

终端显示一次随机 token；打开 http://127.0.0.1:8000 ，粘贴到密码框，生成 DEMO 模拟研报。token 不保存至 URL/localStorage/cookie；不要把终端重定向至共享日志。仅监听回环，Ctrl+C 退出。

API 调用（另一个 bash 终端）：
```bash
read -rsp "Local token: " TOKEN; echo
curl -s -X POST http://127.0.0.1:8000/v1/reports \
  -H "Authorization: Bearer ${TOKEN}" -H "Content-Type: application/json" \
  -d '{"symbol":"DEMO","as_of":"2026-12-27","language":"zh"}'
unset TOKEN
```

只支持虚构 DEMO；AAPL 等真实代码被拒绝。未来日期行在 as_of 之前不可见；fixture 不覆盖所有历史时点。
```bash
python scripts/export_examples.py
python scripts/smoke_http.py
```

## 架构
```text
APP / browser / future BFF
          │ header Bearer, scope, tenant+subject
FastAPI boundary ── public health/static demo shell only
          │
Research Orchestrator → MockProvider (point in time)
          │             Snapshot + source row hashes
          ▼
Local SkillRegistry (allowlist) → deterministic compute
          │                      WACC, EV, DCF, sensitivity, peers, scenarios
          ▼
6 mock role handlers (data/analysis/modeling/bull/bear/report)
          ├───────────────────── code-based committee (ABSTAIN)
          ▼
Independent evidence graph / claim validation / replay
          ▼
Immutable API artifact insert + hash-linked audit events (SQLite)
          ▼
JSON report, Markdown, verify, list, mock holdings preview
          ╳
No broker, no orders, no live market or LLM connection
```

|路径|内容|
|---|---|
|engine/api.py / security.py|认证、scope、owner隔离、限流/大小边界|
|engine/data.py / fixtures/demo.json|合成数据、可得时间、单位/TTM验证|
|engine/compute.py / vendor/|估值模型、FinRobot数学及脱敏函数|
|engine/evidence.py / research.py|证据 DAG、审计、Agent mock、重放|
|engine/skills.py / skills/registry.json|本地白名单 Skills|
|engine/store.py|SQLite 按 tenant+subject 查询、不可覆盖接口|
|examples/browser.html|最小浏览器验证页面，不是 APP UI|
|examples/sample-report.json / .md|实际生成的示例研报|
|tests/test_engine.py / scripts/smoke_http.py|38 项测试、真实本地 HTTP 冒烟|
|docs/API.md / openapi.json|API 请求/响应及契约|
|docs/REUSE_AND_LICENSE.md / upstream-sources.json|源码路径、固定提交、blob SHA、许可核查|
|docs/SECURITY.md / DEPLOY.md|认证设计、安全限制及部署|
|docs/CODEX_HANDOFF.md / AGENTS.md|研发任务和验收|
|third_party/|FinRobot Apache LICENSE、NOTICE、角色提示参考|

## 范围和限制
- 38 项 unittest 全通过；真实 localhost HTTP 冒烟通过。当前六个角色是确定性 mock handler，不是真实 LLM；上游提示仅作参考与版本追踪。下一步模型必须输出受限 Claim，不得自由生成数字或直接调用交易工具。
- Skill registry 执行静态白名单和角色/工具约束；不支持动态插件、进程隔离或实际超时，timeout_seconds 是后续契约。
- 预测只提供人为赋权的内在价值情景，没有校准概率、期限结算和回测；ETF、真实行情/财报/新闻/资金流/宏观、Agent Trading 未接入。
- 同步计算、单工作进程、SQLite；哈希能检测事故篡改但不是防管理员重写的签名账本。Docker 配置未实测；未进行浏览器视觉或生产渗透测试。
- 代码许可不等于市场数据再分发权或金融服务许可；商业发布前做完整 SBOM、数据协议、安全和合规评审。
