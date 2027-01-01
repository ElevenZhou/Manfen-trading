"""Independent V1.1 paper-only reference. No vendor SDK, LLM, network or live adapter."""
from dataclasses import dataclass, asdict
from decimal import Decimal
import hashlib, hmac, json, threading, secrets, math
from datetime import datetime, timezone

def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), allow_nan=False, default=str)
def digest(x): return hashlib.sha256(canonical(x).encode()).hexdigest()
def require(ok, reason):
    if not ok: raise ValueError(reason)
def utc(s):
    v=datetime.fromisoformat(s)
    require(v.tzinfo is not None,'TIMEZONE_REQUIRED')
    return v.astimezone(timezone.utc)
def money(x):
    v=Decimal(str(x)); require(v.is_finite(),'NONFINITE'); return v
@dataclass(frozen=True)
class Observation:
    id:str; symbol:str; available_at:str; observed_at:str; value:str; source:str='fixture'
def point_in_time(rows, as_of):
    cutoff=utc(as_of)
    return [r for r in rows if utc(r.observed_at)<=utc(r.available_at)<=cutoff and r.source=='fixture']
def dcf(cashflows,wacc,g,net_debt,shares):
    v=[float(x) for x in [*cashflows,wacc,g,net_debt,shares]]
    require(all(math.isfinite(x) for x in v),'NONFINITE')
    require(bool(cashflows) and wacc>g>=0 and wacc-g>=.005 and shares>0,'INVALID_ASSUMPTION')
    require(cashflows[-1]>0,'TERMINAL_FCF_NONPOSITIVE')
    n=len(cashflows); result=(sum(f/(1+wacc)**i for i,f in enumerate(cashflows,1))+cashflows[-1]*(1+g)/(wacc-g)/(1+wacc)**n-net_debt)/shares
    require(math.isfinite(result),'NONFINITE'); return result
@dataclass(frozen=True)
class Intent:
    account:str; symbol:str; side:str; qty:int; limit:str; quote_at:str; evidence_id:str; request_id:str
@dataclass(frozen=True)
class Grant:
    intent_hash:str; nonce:str; expires:str; signature:str
class PaperOS:
    """Process-local atomic mock. Production must replace with transactional database/outbox."""
    def __init__(self, cash='10000'):
        self.cash=money(cash); require(self.cash>0,'CASH'); self.pos=0; self._secret=secrets.token_bytes(32)
        self.used=set(); self.requests=set(); self.journal=[]; self.lock=threading.RLock(); self.halted=False
    def record(self,kind,payload):
        body={'seq':len(self.journal)+1,'prev':self.journal[-1]['hash'] if self.journal else 'GENESIS','kind':kind,'payload':payload}
        self.journal.append({**body,'hash':digest(body)})
    def risk(self,i,now,quote):
        require(not TimeError(i,now),'STALE_OR_FUTURE_QUOTE')
        require(not self.halted,'HALTED')
        require(i.account=='paper:demo' and i.symbol=='DEMO','PAPER_SYMBOL_ONLY')
        require(i.side in ('BUY','SELL') and type(i.qty)==int and 0<i.qty<=100,'BAD_ORDER')
        require(bool(i.evidence_id) and bool(i.request_id),'MISSING_EVIDENCE_OR_ID')
        q=money(quote); l=money(i.limit); require(q>0 and l>0,'BAD_PRICE')
        require((i.side=='BUY' and q<=l) or (i.side=='SELL' and q>=l),'LIMIT')
        fee=Decimal('0.01')*i.qty
        require(i.side!='BUY' or (self.cash>=q*i.qty+fee and (self.pos+i.qty)*q<=Decimal('.2')*(self.cash+self.pos*q)),'CASH_OR_EXPOSURE')
        require(i.side!='SELL' or i.qty<=self.pos,'NO_SHORT')
    def approve(self,i,now,expires,quote,*,human_confirmed=False):
        with self.lock:
            require(human_confirmed is True,'HUMAN_GATE')
            self.risk(i,now,quote)
            require(0<(utc(expires)-utc(now)).total_seconds()<=60,'TTL')
            body={'intent_hash':digest(asdict(i)),'nonce':secrets.token_hex(16),'expires':expires}
            sig=hmac.new(self._secret,canonical(body).encode(),'sha256').hexdigest()
            self.record('APPROVED',body); return Grant(**body,signature=sig)
    def execute(self,i,g,now,quote):
        with self.lock:
            try:
                body={k:v for k,v in asdict(g).items() if k!='signature'}
                require(hmac.compare_digest(g.signature,hmac.new(self._secret,canonical(body).encode(),'sha256').hexdigest()),'BAD_SIGNATURE')
                require(g.intent_hash==digest(asdict(i)),'TAMPER')
                require(utc(now)<utc(g.expires),'EXPIRED')
                require(g.nonce not in self.used and i.request_id not in self.requests,'DUPLICATE')
                self.risk(i,now,quote)
                q=money(quote); fee=Decimal('.01')*i.qty
                self.cash+=(q*i.qty if i.side=='SELL' else -q*i.qty)-fee
                self.pos+=i.qty if i.side=='BUY' else -i.qty
                self.used.add(g.nonce); self.requests.add(i.request_id)
                self.record('FILLED',{'intent':asdict(i),'price':str(q),'fee':str(fee),'cash':str(self.cash),'position':self.pos})
                return self.journal[-1]
            except (ValueError,ArithmeticError) as e:
                self.record('REFUSED',{'reason':str(e),'request_id':i.request_id}); raise
    def reconcile(self,cash,position):
        with self.lock:
            ok=money(cash)==self.cash and position==self.pos
            if not ok: self.halted=True
            self.record('RECONCILE',{'ok':ok}); return ok
    def verify_journal(self):
        prev='GENESIS'
        for n,row in enumerate(self.journal,1):
            if row['seq']!=n or row['prev']!=prev or digest({k:v for k,v in row.items() if k!='hash'})!=row['hash']: return False
            prev=row['hash']
        return True
def TimeError(i,now): return not 0<=(utc(now)-utc(i.quote_at)).total_seconds()<=30
def replay(bars, lookback=2,fee=.01):
    """Signal uses prior closes; execution at NEXT open. Synthetic ordered bars only."""
    require(type(lookback)==int and lookback>=2 and math.isfinite(fee) and fee>=0,'BAD_PARAMS')
    last=None; cash=1000.; shares=0; fills=[]; nav=[]
    for k,b in enumerate(bars):
        t=utc(b['timestamp']); require(last is None or t>last,'BAR_ORDER');last=t
        o,c=float(b['open']),float(b['close']);require(all(math.isfinite(v) and v>0 for v in (o,c)),'BAD_BAR')
        if k>=lookback:
            past=[float(x['close']) for x in bars[k-lookback:k]]
            target=int(past[-1]>past[0]); delta=target-shares
            if delta:
                cash-=delta*o+fee; shares+=delta
                fills.append({'signal_at':bars[k-1]['timestamp'],'fill_at':b['timestamp'],'qty':delta,'price':o})
        nav.append(cash+shares*c)
    return {'fills':fills,'nav':nav,'final_nav':nav[-1] if nav else 1000.}
