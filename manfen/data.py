"""Legacy DataGateway contract actually exercised for every selected observation."""
from datetime import datetime,time,timedelta,timezone
from dataclasses import asdict
from .core import *
from contracts import Query,Dataset,Feed,Purpose,License,Evidence,MockProvider,OfflineGateway
FIXTURE=ROOT/'legacy/research_engine/fixtures/demo.json'
# Legacy date-only availability is conservatively eligible at UTC end of day.
def at_end(day):return datetime.combine(datetime.fromisoformat(day).date(),time.max,timezone.utc)
def load_rows():
    f=json.loads(FIXTURE.read_text())
    result=[]
    for row in f['rows']:
        a=at_end(row['available_at'])
        dataset=Dataset.QUOTE if row['key'] in ('price','previous_price') else Dataset.NEWS if row['key'].startswith('catalyst') else Dataset.STATEMENTS
        result.append(dict(evidence_id=hash_of(row),security_id=SYMBOL,provider='mock',dataset=dataset.value,observed_at=ts(a),available_at=ts(a),retrieved_at=ts(a),revision=row['available_at'],units=row['unit'],value=row['value'],currency='USD' if row['unit'].startswith('USD') else None,license_ref='fixture-only:1',raw=row,sha256=hash_of(row),synthetic=True))
    return f,result
class Gateway:
    def __init__(self,as_of,tenant=TENANT):
        self.as_of=utc(as_of);check(tenant==TENANT,'TENANT_DENIED');self.tenant=tenant
    async def snapshot(self,symbol=SYMBOL):
        check(symbol==SYMBOL,'DEMO_ONLY')
        f,rows=load_rows()
        latest={}
        for row in sorted(rows,key=lambda r:r['available_at']):
            if utc(row['available_at'])<=self.as_of:latest[row['raw']['key']]=row
        grants=License('fixture-only','1','mock',frozenset(Dataset),frozenset({Feed.MOCK}),frozenset({Purpose.INTERNAL_RESEARCH}),self.tenant,self.as_of-timedelta(days=1),self.as_of+timedelta(days=1),approved=True)
        output=[]
        for key,row in latest.items():
            ds=Dataset(row['dataset']); a=utc(row['available_at'])
            payload={'price':str(row['value']),'price_kind':'mock'} if ds==Dataset.QUOTE else {'value':row['value']}
            ev=Evidence(row['evidence_id'],ds,symbol,'mock',key,Feed.MOCK,a,a,a,row['revision'],row['currency'] or 'N/A',payload,'fixture-only','1',self.tenant,raw_sha256=row['sha256'])
            q=Query(ds,symbol,self.as_of,Feed.MOCK,Purpose.INTERNAL_RESEARCH,self.tenant,'fixture-user',row['evidence_id'])
            g=OfflineGateway((MockProvider(ev),),(grants,),self.as_of)
            result=await g.fetch(q);g.render(q,result)
            check(result.raw_sha256==hash_of(row['raw']),'HASH_MISMATCH')
            output.append(row)
        snapshot=dict(fixture_version=f['fixture_version'],symbol=symbol,company=f['company'],asset_type=f['asset_type'],as_of=self.as_of.date().isoformat(),rows=[r['raw'] for r in output])
        return dict(schema_version='1.2',mode=MODE,tenant_id=TENANT,as_of=ts(self.as_of),snapshot=snapshot,observations=output,snapshot_hash=hash_of(output))
# Quote for paper trading is a separate immutable, explicit synthetic fixture tape.
QUOTE_TIME='2026-12-29T15:00:00+00:00'
QUOTES={ 'q-demo-1':{'id':'q-demo-1','symbol':SYMBOL,'price':'80.00','timestamp':QUOTE_TIME,'source':'fixture','synthetic':True},
         'q-demo-2':{'id':'q-demo-2','symbol':SYMBOL,'price':'81.00','timestamp':'2026-12-29T15:00:20+00:00','source':'fixture','synthetic':True}}
def quote(qid,now):
    check(qid in QUOTES,'UNKNOWN_QUOTE');q=dict(QUOTES[qid])
    age=(utc(now)-utc(q['timestamp'])).total_seconds()
    check(0<=age<=30,'STALE_OR_FUTURE_QUOTE');q['sha256']=hash_of(q)
    return q
