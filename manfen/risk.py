"""Pure risk calculations, independent from agents and persistence."""
from .core import *
POLICY='paper-risk-1.2'
FEE=Decimal('.01')
def validate_intent(i):
    exact(i,('account_id','symbol','side','quantity','limit_price','quote_id','request_id','evidence_id','policy_version'))
    check(i['account_id']==ACCOUNT and i['symbol']==SYMBOL,'PAPER_ONLY')
    check(i['side'] in ('BUY','SELL') and type(i['quantity']) is int and 1<=i['quantity']<=100,'BAD_ORDER')
    check(cents(i['limit_price'])>0,'BAD_LIMIT')
    for k in ('request_id','evidence_id','quote_id'):identifier(i[k])
    check(i['policy_version']==POLICY,'POLICY_VERSION')
def evaluate(i,q,cash,position,halted):
    validate_intent(i);check(not halted,'HALTED')
    check(q['symbol']==SYMBOL and q['synthetic'] is True and q['id']==i['quote_id'] and q['sha256']==i['evidence_id'],'QUOTE_BINDING')
    price=cents(q['price']);limit=cents(i['limit_price'])
    n=i['quantity'];fee=FEE*n;cost=price*n
    next_cash=cash+(cost if i['side']=='SELL' else -cost)-fee
    next_pos=position+(n if i['side']=='BUY' else -n)
    check((price<=limit if i['side']=='BUY' else price>=limit),'LIMIT')
    check(next_pos>=0,'NO_SHORT');check(next_cash>=0,'INSUFFICIENT_CASH')
    nav=next_cash+next_pos*price
    check(nav>0,'NAV')
    if i['side']=='BUY':check(next_pos*price<=nav*Decimal('.20'),'EXPOSURE')
    return dict(price=str(price),fee=str(fee),cash=str(next_cash),position=next_pos)
