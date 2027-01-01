import sys, os, math, json
sys.dont_write_bytecode=True
def deny(event,args):
    if event.startswith(('socket.connect','socket.getaddrinfo','subprocess.Popen','os.system')):
        raise RuntimeError('OFFLINE_DENIED')
sys.addaudithook(deny)
def check(name, fn):
    try: print(json.dumps({'case':name,'status':'PASS','detail':fn()},default=str))
    except Exception as e: print(json.dumps({'case':name,'status':'FAIL','detail':f'{type(e).__name__}: {e}'}))
sys.path[:0]=['/tmp/trading-audit/'+x for x in ('0','1','7','6/scripts')]
def vibe():
    import pandas as pd
    from backtest.validation import bootstrap_sharpe_ci
    s=pd.Series([100,102,101,104,103,108,106,110],dtype=float)
    x=bootstrap_sharpe_ci(s, n_bootstrap=100, seed=42)
    assert x==bootstrap_sharpe_ci(s,n_bootstrap=100,seed=42) and 'error' not in x
    assert 'error' in bootstrap_sharpe_ci(pd.Series([100,0,110]),n_bootstrap=10)
    return {k:v for k,v in x.items() if k in ('observed_sharpe','ci_lower','ci_upper')}
def fin():
    from finrobot.engine.models.financial import DCFInputs
    from finrobot.engine.compute.operators.dcf import calculate_dcf
    base=DCFInputs(revenue_base=1000,revenue_growth_rates=[.05]*5,ebitda_margin=.2,capex_pct_revenue=.04,nwc_pct_revenue=.01,da_pct_revenue=.03,risk_free_rate=.04,beta=1,equity_risk_premium=.05,cost_of_debt=.05,debt_ratio=.2,terminal_growth_rate=.02,shares_outstanding=100,net_debt=100)
    x=calculate_dcf(base,wacc_override=.09); y=calculate_dcf(base,wacc_override=.12)
    d=x.model_dump(); e=y.model_dump()
    print('DCF_KEYS',list(d))
    key=next(k for k in ('implied_price','fair_value_per_share','price_per_share','target_price','intrinsic_value_per_share') if k in d)
    assert d[key]>e[key]>0
    return {key:d[key],'higher_wacc':e[key]}
def skills():
    from market_regime_decision_diff import parse_conditions, ConditionsError, holds
    assert parse_conditions(b'{"schema_version":1,"conditions":[]}')==[]
    for payload in [b'{"schema_version":1,"schema_version":1,"conditions":[]}',b'{"schema_version":NaN,"conditions":[]}']:
        try: parse_conditions(payload)
        except ConditionsError: pass
        else: raise AssertionError('invalid accepted')
    assert holds(3,'gt',2)
    return 'duplicate key and NaN rejected'
def hedge():
    from hedge_fund.brokers.sim import SimBroker
    from hedge_fund.brokers.models import Order
    b=SimBroker(1000); b.place_order(Order(ticker='DEMO',side='buy',quantity=10,price=10))
    assert b.cash()==900 and b.positions()['DEMO'].shares==10
    b.place_order(Order(ticker='DEMO',side='sell',quantity=10,price=12))
    assert b.cash()==1020 and b.positions()=={}
    b.place_order(Order(ticker='DEMO',side='buy',quantity=200,price=10))
    assert b.cash()<0
    return 'round trip cash=1020; overspend allowed upstream, must add hard guard'
for name,fn in [('Vibe bootstrap deterministic + invalid equity',vibe),('FinRobot DCF monotonic',fin),('Claude Skills conditions parser',skills),('AI Hedge Fund simulation risk boundary',hedge)]: check(name,fn)
