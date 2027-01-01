from __future__ import annotations
import hashlib,json,re,sys
from pathlib import Path
from datetime import datetime,timezone
from decimal import Decimal,InvalidOperation
ROOT=Path(__file__).resolve().parents[1]
for p in (ROOT/'legacy/panxianzhi_data_v1', ROOT/'legacy/research_engine'):
    sys.path.insert(0,str(p))
MODE='SIMULATION_ONLY'
TENANT='demo-tenant'
ACCOUNT='paper:demo'
SYMBOL='DEMO'
class Refused(ValueError): pass
def check(ok,code):
    if not ok: raise Refused(code)
def utc(x):
    try: t=datetime.fromisoformat(x) if isinstance(x,str) else x
    except ValueError as e: raise Refused('INVALID_TIME') from e
    check(isinstance(t,datetime) and t.tzinfo is not None and t.utcoffset() is not None,'TIMEZONE_REQUIRED')
    return t.astimezone(timezone.utc)
def ts(x):return utc(x).isoformat()
def canonical(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':'))
def hash_of(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def decimal(x):
    check(type(x) in (str,int,Decimal),'DECIMAL_REQUIRED')
    try: v=Decimal(x)
    except InvalidOperation as e:raise Refused('INVALID_DECIMAL') from e
    check(v.is_finite() and abs(v)<=Decimal('1000000000000'),'INVALID_DECIMAL')
    return v
def cents(x):
    v=decimal(x); check(v==v.quantize(Decimal('.01')),'CENT_PRECISION');return v
def exact(x,keys):
    check(isinstance(x,dict) and set(x)==set(keys),'SCHEMA_FIELDS')
def identifier(x):
    check(isinstance(x,str) and re.fullmatch(r'[a-zA-Z0-9_.:-]{1,100}',x) is not None,'INVALID_ID')
    return x
