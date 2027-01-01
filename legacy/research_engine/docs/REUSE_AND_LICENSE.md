# FinRobot V2 源码 & 许可核查
日期 2026-12-29；AI4Finance-Foundation/FinRobot，master HEAD 6b1a4f7588b9ce32aecd4bdd454f9d73c6b9b44e。finrobot_desktop/pyproject.toml 声明 version 2.0.0 / Apache-2.0。README 声明 9 Agents、56 Skills、7 pipelines、26财务计算+6audit operators。数量为上游声明，不是原型安装或性能证明。查阅了 README、根/子目录许可、NOTICE、认证、server、settings、SDK、dev.sh、Vite、pipeline、agents、skills、DCF、WACC、multiples、audit、transcript。具体路径、blob SHA、固定提交链接在 upstream-sources.json；初读 master 的 README、Desktop LICENSE、auth.py、server.py、settings.py、dev.sh、equity_research.py、SDK、ATTRIBUTION.md、pyproject.toml 已再次按固定 commit 获取并确认 blob SHA 一致；其余成功文件直接按固定提交获取。Codex 仍应 checkout 并比对 blob。

|上游路径（相对于 finrobot_desktop/）|核查结果|落地|
|---|---|---|
|finrobot/engine/compute/operators/wacc.py|CAPM、资本结构加权|直接抽取 calculate_wacc，保留公式代码及注释|
|finrobot/engine/compute/operators/multiples.py|EV 债务、现金、优先股、少数股东权益|直接抽取 calculate_ev；自研小型 peer median/门禁|
|finrobot/engine/compute/operators/dcf.py|结构化 FCFF、折现、Gordon 终值、权益桥；禁止负价值及过小 spread|自研简化 FCFF，复用 MIN_GORDON_SPREAD=.015 门禁理念；不声称与上游模型等价|
|finrobot/engine/agents/factory.py、instructions/*|角色加载，data 有读取工具|六个 mock 角色；六份 Apache 提示原文在 third_party/agent_prompts，运行时记录 hash，不直接执行上游 prompt|
|bull/bear/judge/synthesis instructions|论证绑定 evidence id；上游 judge 强制方向|复用约束，但改确定性 ABSTAIN，不强制建议|
|finrobot/engine/pipelines/equity_research.py、base.py|有依赖的多步流程、验证/重试|小型固定 Orchestrator+重放，不自动重试|
|finrobot/engine/skills/registry.py|加载并检索 SKILL.md|自研静态 allowlist，执行角色/工具授权，不扫描外部文本插件|
|skills/financial-analysis/dcf-model、equity-research/initiating-coverage、thesis-tracker、catalyst-calendar|估值、公司覆盖、论点、事件日历工作方法|原创六个本地契约；不复制 Skills 正文或第三方模板|
|finrobot/engine/compute/operators/audit/{narrative_numeric_grounding,ev_bridge}.py|数字出现检测为警告，并非严格匹配白名单；EV 缺项应标记|更严格禁止 mock claim 内数字，引用 ID 必须存在；关键 EV 缺项拒绝；重放；语义验证待扩展|
|finrobot/audit/transcript.py|append-only 转录和 credential-pattern scrub|直接抽取 _scrub_secrets/_scrub_data 及 regex；自研审计哈希链|
|finrobot/sdk.py|默认真实 providers/model|不直接安装/初始化；后续仅抽取受控叶子模块|
|auth.py, server.py, routes/settings.py, dev.sh, desktop/vite.config.ts|capability；dev 无 token no-op|自研 fail-closed API；不代理上游路由|

直接复用标记修改，包含 FinRobot LICENSE/NOTICE。未复制完整 app、logo、商标、商业数据或 GUI。原创部分商业发布许可由项目所有者最终确定；不擅自开源用户项目。

## Skills 许可差异（暂停直接复制）
FinRobot skills/ATTRIBUTION.md 声称来源 Anthropic financial-services-plugins、MIT、2026-03-31 转换。UPSTREAM_VERSION.txt 仅有本地路径和日期，无 upstream commit。原仓库 API 返回迁移重定向；当前 anthropics/financial-services 根 LICENSE 返回 Apache-2.0（blob d645695673349e3947e8e5ae42332d0ac3164cd7）。这不证明历史 MIT 声明有误，但无法确认精确历史内容/许可。因此不复制 Skills 正文，仅借鉴通用研究工作方法。合作伙伴 LSEG/S&P 及付费 connector 不复用。未来需定位历史 commit、每文件许可/NOTICE、数据及第三方条款。

## 发布门禁
Apache 2.0 一般允许商业使用和修改分发，要求许可副本、显著变更声明、版权归属和适用 NOTICE；不授权商标或真实数据。参照 https://www.apache.org/licenses/LICENSE-2.0 。本包包含 FinRobot Desktop LICENSE、根 NOTICE；非法律意见。开发依赖（FastAPI/Pydantic/Uvicorn/Starlette/HTTPX及传递依赖）还需完整锁、SBOM及许可证核查。真实 SEC/API、FMP、yfinance、新闻/社交、付费行情的使用、缓存、再分发须分别查条款。模拟输入本地构造，无真实数据账户、API key、LLM或券商。
