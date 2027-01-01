"""Deterministic calculations, no LLM or I/O. Source reuse in vendor module."""
from __future__ import annotations
import math
from statistics import median
from .vendor.finrobot_math import calculate_wacc, calculate_ev

MIN_SPREAD = .015 # FinRobot valuation_thresholds.py; policy floor, not calibrated here.

def dcf(fcff: float, growth: float, wacc: float, terminal_growth: float,
        net_claims: float, shares: float, years: int = 5) -> dict:
    vals = [fcff,growth,wacc,terminal_growth,net_claims,shares]
    if not all(math.isfinite(v) for v in vals) or shares <= 0 or fcff <= 0 or not 1 <= years <= 20:
        raise ValueError("Invalid FCFF/share/horizon")
    if not 0 < wacc < 1 or growth <= -1 or terminal_growth <= -1 or wacc-terminal_growth < MIN_SPREAD:
        raise ValueError("Invalid growth/discount spread")
    cashflows = [fcff*(1+growth)**t for t in range(1,years+1)]
    pv_explicit = sum(cf/(1+wacc)**t for t,cf in enumerate(cashflows,1))
    tv = cashflows[-1]*(1+terminal_growth)/(wacc-terminal_growth)
    pv_terminal = tv/(1+wacc)**years
    ev = pv_explicit + pv_terminal
    equity = ev - net_claims
    if equity <= 0 or not math.isfinite(equity):
        raise ValueError("Non-positive/nonfinite equity")
    return {"cashflows_usd_m":cashflows, "pv_explicit_usd_m":pv_explicit,
            "pv_terminal_usd_m":pv_terminal,"enterprise_value_usd_m":ev,
            "equity_value_usd_m":equity,"price":equity/shares}

def run_compute(e):
    v=e.value
    basis="TTM 2026-09-30"
    d=e.derived
    d("market_cap",v("price")*v("shares"),"USD million","quote × last disclosed shares",["price","shares"],"market_cap")
    bridge=["debt","cash","preferred","nci"]
    d("net_claims",v("debt")-v("cash")+v("preferred")+v("nci"),"USD million","2026-09-30",bridge,"net_claims")
    d("ev",calculate_ev(v("market_cap"),v("debt"),v("cash"),v("preferred"),v("nci")),"USD million","quote × last disclosed balance sheet",["market_cap"]+bridge,"finrobot.calculate_ev")
    d("revenue_growth",v("revenue")/v("revenue_prior")-1,"ratio",basis,["revenue","revenue_prior"],"growth")
    d("ebitda_margin",v("ebitda")/v("revenue"),"ratio",basis,["ebitda","revenue"],"margin")
    d("net_margin",v("net_income")/v("revenue"),"ratio",basis,["net_income","revenue"],"margin")
    d("ev_ebitda",v("ev")/v("ebitda"),"x",basis,["ev","ebitda"],"multiple")
    d("return_lookback",v("price")/v("previous_price")-1,"ratio","fixture quote-to-quote (not annualized)",["price","previous_price"],"return")
    for k,x in {"risk_free":.04,"beta":1.15,"erp":.05,"cost_debt":.055,"tax":.21,"debt_ratio":.15,"tg":.025,
                "growth_base":.09,"growth_bear":.03,"growth_bull":.15,"prob_bear":.25,"prob_base":.5,"prob_bull":.25,
                "wacc_delta":.01,"tg_delta":.005}.items():
        e.assumption(k,x,"ratio" if k!="beta" else "x","synthetic analyst scenario; not observed")
    e.assumption("years",5,"years","explicit projection horizon")
    e.assumption("divergence_limit",2,"x","prototype cross-method disagreement gate")
    e.assumption("tc_share_warning",.8,"ratio","prototype terminal-value concentration warning")
    keys=["risk_free","beta","erp","cost_debt","tax","debt_ratio"]
    cost_equity,wacc=calculate_wacc(*(v(k) for k in keys))
    d("cost_equity",cost_equity,"ratio","CAPM assumption",keys[:3],"finrobot.calculate_wacc")
    d("wacc",wacc,"ratio","discount rate assumption",keys,"finrobot.calculate_wacc")
    vals={}
    for case in ("bear","base","bull"):
        deps=["fcff",f"growth_{case}","wacc","tg","net_claims","shares","years"]
        output=dcf(*(v(k) for k in deps))
        d("dcf_"+case+"_detail",output,"structured USD million and USD/share","5-year FCFF model",deps,"dcf")
        d("dcf_"+case,output["price"],"USD/share","as-of intrinsic valuation",["dcf_"+case+"_detail"],"select.price")
        vals[case]=output["price"]
    d("terminal_share",v("dcf_base_detail")["pv_terminal_usd_m"]/v("dcf_base_detail")["enterprise_value_usd_m"],"ratio","base DCF",["dcf_base_detail"],"terminal_share")
    peer_keys=["peer_a_ev_ebitda","peer_b_ev_ebitda","peer_c_ev_ebitda"]
    valid=[v(k) for k in peer_keys if .5<=v(k)<=50]
    if len(valid)<3: raise ValueError("Insufficient comparable peers")
    d("peer_median",median(valid),"x",basis,peer_keys,"peer_median")
    comp=(v("peer_median")*v("ebitda")-v("net_claims"))/v("shares")
    if comp<=0: raise ValueError("Nonpositive comps equity")
    d("comps_price",comp,"USD/share","as-of relative valuation",["peer_median","ebitda","net_claims","shares"],"comps")
    d("method_divergence",max(comp,vals["base"])/min(comp,vals["base"]),"x","base DCF vs comps",["dcf_base","comps_price"],"divergence")
    d("valuation_range",[min(vals["bear"],comp),max(vals["bull"],comp)],"USD/share","scenario + comparable range",["dcf_bear","dcf_bull","comps_price"],"range")
    if v("method_divergence") <= v("divergence_limit"):
        d("valuation_mid",(comp+vals["base"])/2,"USD/share","equal-weight illustrative midpoint",["dcf_base","comps_price","method_divergence","divergence_limit"],"midpoint")
    grid=[]
    for wo in (-1,0,1):
        row=[]
        for go in (-1,0,1):
            try:
                row.append(dcf(v("fcff"),v("growth_base"),wacc+wo*v("wacc_delta"),v("tg")+go*v("tg_delta"),v("net_claims"),v("shares"),v("years"))["price"])
            except ValueError:
                row.append(None)
        grid.append(row)
    d("sensitivity",{"wacc":[wacc+i*v("wacc_delta") for i in (-1,0,1)],"terminal_growth":[v("tg")+i*v("tg_delta") for i in (-1,0,1)],"prices":grid},"USD/share","base FCFF, row WACC, column terminal growth",["fcff","growth_base","wacc","tg","net_claims","shares","years","wacc_delta","tg_delta"],"sensitivity")
    # A deliberately uncalibrated probability illustration, not a market prediction.
    weights=[v(f"prob_{s}") for s in ("bear","base","bull")]
    if any(x<0 or x>1 for x in weights) or not math.isclose(sum(weights),1):
        raise ValueError("Invalid scenario weights")
    d("scenario_weighted_value",sum(weights[i]*vals[s] for i,s in enumerate(("bear","base","bull"))),"USD/share","weighted intrinsic scenario, not expected trading return",["prob_bear","prob_base","prob_bull","dcf_bear","dcf_base","dcf_bull"],"scenario_weighted")
