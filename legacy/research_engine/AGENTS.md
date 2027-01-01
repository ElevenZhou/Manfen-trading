# Codex instructions — PanXianzhi Research Engine

Read README.md and docs/CODEX_HANDOFF.md before changes. User approved ONLY simulation-only research. Never add real data/LLM paid calls, broker accounts, order execution or paper order submission without separate explicit project approval. Do not connect accounts. Do not expose upstream FinRobot settings/chat/dev API. Do not publish this repository without authorization.

Hard gates:
1. Fail-closed authentication, scope + server-derived tenant/subject checks on all API except public health/static shell. No URL tokens, wildcard origin, dev auth bypass, or logging secrets.
2. All numbers originate in deterministic code or typed factual/assumption evidence. Model cannot calculate or modify values. Link every claim to evidence IDs; no silent guessing.
3. available_at <= as_of. Future production uses timezone-aware timestamps, filing versions, raw hash and license scope. Never use outcomes from the future.
4. Never promote scenario weights into calibrated prediction. Never produce a trading direction from synthetic data. ABSTAIN and execution_allowed=false.
5. Maintain schema/version, prompt/skill/code hashes and replay compatibility. No overwriting historical reports. Document limitations.
6. Only confirmed licensed source; preserve FinRobot LICENSE/NOTICE, mark changes. Do not copy Skills text until license lineage confirmed.
7. Run python -m unittest discover -s tests -v, python scripts/smoke_http.py, python scripts/export_examples.py before handoff. Update OpenAPI, examples, test evidence, document untested areas.
