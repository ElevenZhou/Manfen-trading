"""Orchestrated six specialist mock roles and deterministic separate validation."""
from datetime import date
from pathlib import Path
from typing import Protocol
import json
import re
from .data import MockProvider, ingest, ROOT
from .compute import run_compute
from .evidence import digest, file_digest, validate_graph
from .models import Claim, ReportRequest
from .vendor.finrobot_redaction import _scrub_data
from .skills import SkillRegistry

VERSION="1.0.0"
SKILLS=ROOT/"skills/registry.json"
PROMPTS=ROOT/"third_party/agent_prompts"
MOCK_ROLE_VERSION="rule-agent-v1"
SECTIONS=[
 ("summary","研究摘要","Research summary"),
 ("company","公司与业务","Company and business"),
 ("financials","财务表现","Financials"),
 ("valuation","估值与敏感性","Valuation and sensitivity"),
 ("news","事件与催化剂","Events and catalysts"),
 ("technical","技术与趋势","Technical and trend"),
 ("peers","竞争与可比公司","Peers"),
 ("bull","多头论证","Bull case"),
 ("bear","空头论证","Bear case"),
 ("committee","投委会与反证","Committee and falsification"),
 ("forecast","预测情景（未校准）","Forecast scenarios (uncalibrated)"),
 ("tracking","持仓与论点追踪","Portfolio and thesis monitoring"),
 ("limitations","数据限制及声明","Limitations and disclaimer")]

class Agent(Protocol):
    def claims(self, role: str, e, language: str) -> list[Claim]: ...

class MockAgent:
    """The prompts are preserved as upstream reference; mock rules intentionally never invoke an LLM."""
    def claims(self, role, e, language):
        v=e.value
        zh=language=="zh"
        def c(z,en,ids):
            return Claim(role=role,text=z if zh else en,evidence_ids=ids)
        if role=="data":
            return [c("模拟事实快照已锁定；报价与财报披露口径不同。","Synthetic snapshot fixed; quote and reporting periods differ.",["price","revenue","shares"])]
        if role=="analysis":
            return [c("基于模拟财报分析收入变化、盈利与现金流。","Review revenue change, profitability and cash flow from the mock filing.",["revenue","revenue_growth","ebitda_margin","net_margin","fcff"]),
                    c("该模拟催化事件的预期日期须跟踪，不代表确定发生。","Track the fictional catalyst date; occurrence is not established.",["catalyst","catalyst_date"])]
        if role=="modeling":
            return [c("自由现金流模型依赖折现率与长期增长假设，结果须与可比估值交叉验证。","FCFF results rely on discount and growth assumptions; compare against peers.",["wacc","tg","growth_base","dcf_base","comps_price","valuation_range","sensitivity"])]
        if role=="bull":
            return [c("若收入与盈利持续改善，现金流扩张可支撑较高内在价值；该条件尚待验证。","Continued positive revenue growth and profitability could support cash-flow expansion; conditional, not verified.",["revenue_growth","ebitda_margin","growth_bull","dcf_bull"])] if v("revenue_growth")>0 and v("ebitda_margin")>0 else []
        if role=="bear":
            return [c("低增长情景及终值集中会放大模型对假设的依赖，盈利承压可削弱估值。","Lower growth and terminal-value concentration increase model dependence; margin pressure could weaken valuation.",["growth_bear","dcf_bear","terminal_share","wacc"])]
        if role=="report":
            return [c("情景权重为人为输入，不能视为经过历史校准的市场概率。","Scenario weights are manual assumptions, not empirically calibrated market probabilities.",["prob_bear","prob_base","prob_bull","scenario_weighted_value"])]
        raise ValueError("unknown role")

def verify_claims(claims: list[dict], items: dict[str, dict]) -> None:
    for raw in claims:
        claim=Claim.model_validate(raw)
        if re.search(r"\d",claim.text):
            raise ValueError("Unbound numeric text; use evidence_ids and renderer")
        if len(set(claim.evidence_ids))!=len(claim.evidence_ids) or any(i not in items for i in claim.evidence_ids):
            raise ValueError("Unknown or duplicate evidence reference")

def make_report(snapshot: dict, language="zh", agent: Agent|None=None) -> dict:
    request=ReportRequest(symbol=snapshot["symbol"],as_of=snapshot["as_of"],language=language)
    registry=SkillRegistry(SKILLS)
    registry.authorize("research.snapshot","data",["mock.read"])
    registry.authorize("research.financial_analysis","analysis",["compute.ratios","compute.ev"])
    registry.authorize("research.valuation_dcf","modeling",["compute.wacc","compute.dcf","compute.comps"])
    registry.authorize("research.catalyst_calendar","analysis",["mock.read"])
    for side in ("bull","bear","judge"):
        registry.authorize("research.thesis_review",side)
    registry.authorize("research.report","report",["render.markdown"])
    e=ingest(snapshot)
    run_compute(e)
    v=e.value
    zh=language=="zh"
    agent=agent or MockAgent()
    skill_versions=registry.versions()
    role_results={}
    trace=[]
    def event(stage, payload):
        prev=trace[-1]["hash"] if trace else "GENESIS"
        row={"sequence":len(trace),"stage":stage,"payload":_scrub_data(payload),"previous_hash":prev}
        row["hash"]=digest(row)
        trace.append(row)
    snapshot_id=digest(snapshot)
    event("DATA_READY",{"snapshot_id":snapshot_id,"skill_registry_hash":registry.hash,"skills":["research.snapshot"]})
    event("COMPUTED",{"evidence_hash":digest(list(e.items.values())),"skills":["research.financial_analysis","research.valuation_dcf"]})
    for role in ("data","analysis","modeling","bull","bear","report"):
        rs=[x.model_dump() for x in agent.claims(role,e,language)]
        verify_claims(rs,e.items)
        if any(c["role"]!=role for c in rs): raise ValueError("Role mismatch")
        role_results[role]=rs
        event("AGENT_COMPLETED",{"role":role,"mode":MOCK_ROLE_VERSION,"upstream_reference_hash":file_digest(PROMPTS/(role+"_agent.md")),"output_hash":digest(rs)})
    # Fail closed on data/coherence, and never force a trading direction.
    claims=[c for seq in role_results.values() for c in seq]
    warnings=["Synthetic data; not market data or investment advice.","No calibrated forecast, price prediction or trading recommendation."]
    quote_age=(request.as_of-date.fromisoformat(e.items["price"]["available_at"])).days
    if quote_age>7: warnings.append("Fixture quote older than seven calendar days.")
    if v("terminal_share")>v("tc_share_warning"): warnings.append("Terminal value concentration exceeds prototype policy.")
    if "valuation_mid" not in e.items: warnings.append("Valuation methods disagree; midpoint withheld.")
    if not role_results["bull"] or not role_results["bear"]: warnings.append("One side lacks supporting evidence.")
    committee={"status":"RESEARCH_ONLY","direction":"ABSTAIN","reason":"模拟数据不可用于真实投资；仅比较假设。" if zh else "Fictional inputs; abstain from investment direction.",
               "swing_factors":["growth_base","wacc","tg","terminal_share"],"counterevidence":["growth_bear","dcf_bear","comps_price"],
               "execution_allowed":False}
    claims.append(Claim(role="judge",text="若现金流增速或折现率假设失效，应重做估值而不是自动交易。" if zh else "Recalculate if cash-flow growth or discount assumptions fail; never trade automatically.",evidence_ids=committee["swing_factors"]+committee["counterevidence"]).model_dump())
    verify_claims(claims,e.items)
    def section(key,text,ids,roles=()):
        meta=next(s for s in SECTIONS if s[0]==key)
        if any(i not in e.items for i in ids): raise ValueError("Missing section evidence")
        return {"id":key,"title":meta[1 if zh else 2],"text":text,"evidence_ids":ids,"claims":[c for c in claims if c["role"] in roles]}
    sections=[
        section("summary",committee["reason"],["price","valuation_range"]+(["valuation_mid"] if "valuation_mid" in e.items else []),("data",)),
        section("company",snapshot["company"],["revenue","shares"]),
        section("financials","模拟财务指标" if zh else "Synthetic financial metrics",["revenue","revenue_prior","revenue_growth","ebitda","ebitda_margin","net_income","net_margin","fcff"],("analysis",)),
        section("valuation","情景估值不是目标价。" if zh else "Scenario valuations are not price targets.",["market_cap","ev","net_claims","cost_equity","wacc","tg","years","dcf_base_detail","dcf_bear","dcf_base","dcf_bull","comps_price","method_divergence","valuation_range","terminal_share","sensitivity"],("modeling",)),
        section("news","模拟催化事件，非新闻源。" if zh else "Fictional catalyst, not a news feed.",["catalyst","catalyst_date"]),
        section("technical","非复权模拟报价变化，不能视为技术因子回测。" if zh else "Mock quote change; not an adjusted technical backtest.",["price","previous_price","return_lookback"]),
        section("peers","同业样本为人工构造。" if zh else "Peers are fabricated for testing.",["ev_ebitda","peer_a_ev_ebitda","peer_b_ev_ebitda","peer_c_ev_ebitda","peer_median"]),
        section("bull","条件性论证" if zh else "Conditional case",["growth_bull","dcf_bull"],("bull",)),
        section("bear","反证与不确定性" if zh else "Counter-evidence and uncertainty",["growth_bear","dcf_bear","terminal_share"],("bear",)),
        section("committee",committee["reason"],committee["swing_factors"]+committee["counterevidence"],("judge",)),
        section("forecast","人工情景权重；非时序预测、非校准概率。" if zh else "Manual weights; not a calibrated time-series forecast.",["prob_bear","prob_base","prob_bull","dcf_bear","dcf_base","dcf_bull","scenario_weighted_value"],("report",)),
        section("tracking","监控模拟事件与现金流假设；持仓另由只读诊断接口处理。" if zh else "Monitor event and cash-flow thesis; holdings preview is separate.",["catalyst_date","fcff","growth_base"]),
        section("limitations","无真实数据、新闻、宏观、机构资金、ETF、交易账户或交易执行。" if zh else "No real market/news/macro/flow/ETF data or trading accounts or execution.",[])
    ]
    validate_graph(list(e.items.values()),snapshot["as_of"])
    event("VALIDATED",{"claims_hash":digest(claims),"status":"PASS","warnings":warnings})
    event("PUBLISHED_MOCK",{"sections_hash":digest(sections),"execution_allowed":False})
    artifact={"schema_version":"1.0","engine_version":VERSION,"mode":"SIMULATION_ONLY",
              "as_of":snapshot["as_of"],"symbol":snapshot["symbol"],"language":language,
              "snapshot":snapshot,"snapshot_id":snapshot_id,"skills":skill_versions,
              "model_id":MOCK_ROLE_VERSION,"agent_outputs":role_results,"claims":claims,
              "evidence":list(e.items.values()),"sections":sections,"committee":committee,
              "forecast":{"kind":"uncalibrated_intrinsic_scenarios","probabilities_are_assumptions":True,"horizon_end":None,
                          "scenario_evidence_ids":["dcf_bear","dcf_base","dcf_bull","prob_bear","prob_base","prob_bull"],"settlement":None},
              "warnings":warnings,"missing_data":["real_price","actual_news","ownership","macro","fund_flows","calibrated_forecast","ETF_NAV","adjusted_history"],
              "audit":{"status":"PASS_MOCK","events":trace,"head_hash":trace[-1]["hash"]}}
    artifact["artifact_hash"]=digest(artifact)
    return artifact

def verify_artifact(artifact: dict) -> bool:
    try:
        if artifact["artifact_hash"]!=digest({k:v for k,v in artifact.items() if k!="artifact_hash"}): return False
        validate_graph(artifact["evidence"],artifact["as_of"])
        events=artifact["audit"]["events"]
        prev="GENESIS"
        for n,ev in enumerate(events):
            if ev["sequence"]!=n or ev["previous_hash"]!=prev or ev["hash"]!=digest({k:v for k,v in ev.items() if k!="hash"}): return False
            prev=ev["hash"]
        if prev!=artifact["audit"]["head_hash"]: return False
        return make_report(artifact["snapshot"],artifact["language"])==artifact
    except (ValueError,KeyError,TypeError,LookupError,OverflowError):
        return False

def run_report(request: ReportRequest) -> dict:
    return make_report(MockProvider().snapshot(request.symbol, request.as_of),request.language)

def markdown(report: dict) -> str:
    items={x["id"]:x for x in report["evidence"]}
    parts=[f"# {report['symbol']} — SIMULATION ONLY",f"As of: {report['as_of']} | Snapshot: {report['snapshot_id']}", "NOT INVESTMENT ADVICE. NO TRADING."]
    def render(id):
        row=items[id]; value=row["value"]
        if isinstance(value,float):
            value=f"{value:.2%}" if row["unit"]=="ratio" else f"{value:.4f}"
        elif isinstance(value,(dict,list)):
            value=json.dumps(value,ensure_ascii=False,separators=(",",":"))
        return f"- `{id}`: {value} ({row['unit']}; {row['period']}; available {row['available_at']}; {row['kind']}; hash {row['hash'][:12]})"
    for sec in report["sections"]:
        parts += ["",f"## {sec['title']}",sec["text"]]
        ids=list(sec["evidence_ids"])
        for claim in sec["claims"]:
            parts.append(f"- **{claim['role']}**: {claim['text']} [evidence: {', '.join(claim['evidence_ids'])}]")
            ids.extend(claim["evidence_ids"])
        parts += [render(i) for i in dict.fromkeys(ids)]
    parts += ["","## Warnings"]+["- "+x for x in report["warnings"]]+["","## Audit",f"Artifact SHA256: {report['artifact_hash']}",f"Audit head: {report['audit']['head_hash']}"]
    return "\n".join(parts)+"\n"
