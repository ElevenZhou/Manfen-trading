"""Bounded deterministic specialist runtime; no LLM, custom skill or remote tools."""
import asyncio,copy
from .core import *
from .data import Gateway,load_rows
from engine.research import make_report,verify_artifact,markdown
def codehash():
    return hashlib.sha256((ROOT/'legacy/research_engine/engine/compute.py').read_bytes()+
                          (ROOT/'legacy/research_engine/engine/vendor/finrobot_math.py').read_bytes()).hexdigest()
def receipts(legacy):
    by_id={v['id']:v for v in legacy['evidence']}
    return [dict(receipt_id=v['id'],formula_id=v['operator'],version='1.0.0',code_sha=codehash(),
                 input_hash=hash_of([by_id[k]['hash'] for k in v['inputs']]),
                 inputs=v['inputs'],output=v['value'],unit=v['unit'],status='OK',warnings=[])
            for v in legacy['evidence'] if v['kind']=='computed']
REGISTRY=ROOT/'skills/registry.json'
ROLES=('research_lead','fundamental','market_news','bull','bear','portfolio_narrator')
class Skills:
    def __init__(self):
        content=json.loads(REGISTRY.read_text()); self.hash=hash_of(content)
        check(content['mode']=='fixture_only','BAD_REGISTRY')
        self.by_role={x['role']:x for x in content['skills']}
        check(set(self.by_role)==set(ROLES) and len(content['skills'])==6,'BAD_REGISTRY')
        for item in self.by_role.values():
            check(set(item['tools'])<={'evidence.get','portfolio.snapshot'} and 1<=item['max_steps']<=4,'SCOPE_DENIED')
    def permit(self,role,tool):
        check(role in self.by_role and tool in self.by_role[role]['tools'],'SCOPE_DENIED')
class AgentRuntime:
    def __init__(self,max_parallel=2,timeout=5):
        check(type(max_parallel)==int and 1<=max_parallel<=3 and 0<timeout<=10,'BUDGET')
        self.registry=Skills();self.max_parallel=max_parallel;self.timeout=timeout
    async def run(self,as_of,run_id='research-demo',symbol=SYMBOL):
        identifier(run_id);check(symbol==SYMBOL,'DEMO_ONLY');events=[]
        def event(kind,payload):
            body=dict(seq=len(events)+1,kind=kind,payload=payload,prev=events[-1]['hash'] if events else 'GENESIS')
            events.append(dict(body,hash=hash_of(body)))
        event('RECEIVED',{'run_id':run_id})
        try:
            normalized=await asyncio.wait_for(Gateway(as_of).snapshot(symbol),self.timeout)
            event('DATA_READY',{'hash':normalized['snapshot_hash']})
            legacy=make_report(normalized['snapshot'])
            check(verify_artifact(legacy),'LEGACY_VERIFY_FAILED')
            event('COMPUTED',{'artifact_hash':legacy['artifact_hash']})
            items={x['id']:x for x in legacy['evidence']}
            semaphore=asyncio.Semaphore(self.max_parallel)
            mapping={'research_lead':'data','fundamental':'analysis','market_news':'analysis','bull':'bull','bear':'bear','portfolio_narrator':'report'}
            async def agent(role):
                async with semaphore:
                    self.registry.permit(role,'evidence.get')
                    await asyncio.sleep(0)
                    claims=copy.deepcopy(legacy['agent_outputs'][mapping[role]])
                    if role=='market_news':claims=[c for c in claims if 'catalyst' in c['evidence_ids']]
                    if role=='fundamental':claims=[c for c in claims if 'revenue' in c['evidence_ids']]
                    # Evidence references are grounded by legacy deterministic renderer.
                    check(len(claims)<=self.registry.by_role[role]['max_steps'],'STEP_BUDGET')
                    for c in claims:
                        check(all(i in items for i in c['evidence_ids']),'UNKNOWN_EVIDENCE')
                        c['role']=role;c['type']='OPINION'
                    return dict(role=role,skill=self.registry.by_role[role]['id'],claims=claims,steps=len(claims),mode='RULE_MOCK')
            agents=await asyncio.wait_for(asyncio.gather(*(agent(r) for r in ROLES)),self.timeout)
            for a in agents:event('AGENT_COMPLETED',{'role':a['role'],'hash':hash_of(a)})
            check(agents[3]['claims'] and agents[4]['claims'],'MISSING_BULL_BEAR')
            event('BULL_BEAR_REVIEW',{'direction':'ABSTAIN'})
            event('CLAIM_VALIDATED',{'legacy_hash':legacy['artifact_hash']})
            event('REPORT_READY',{'execution_allowed':False})
            result=dict(schema_version='1.2',mode=MODE,trace_id=run_id,tenant_id=TENANT,run_id=run_id,as_of=ts(as_of),status='OK',errors=[],provenance=normalized['observations'],snapshot_hash=normalized['snapshot_hash'],registry_hash=self.registry.hash,agents=agents,report=legacy,compute_receipts=receipts(legacy),events=events,execution_allowed=False)
        except (ValueError,LookupError,TimeoutError) as e:
            event('BLOCKED',{'error':type(e).__name__})
            result=dict(schema_version='1.2',mode=MODE,trace_id=run_id,tenant_id=TENANT,run_id=run_id,as_of=ts(as_of),status='BLOCKED',errors=[{'code':type(e).__name__,'retriable':False}],provenance=[],events=events,execution_allowed=False)
        return dict(result,artifact_hash=hash_of(result))
def verify_run(result):
    try:
        check(result['artifact_hash']==hash_of({k:v for k,v in result.items() if k!='artifact_hash'}),'ARTIFACT')
        prev='GENESIS'
        for n,e in enumerate(result['events'],1):
            check(e['seq']==n and e['prev']==prev and e['hash']==hash_of({k:v for k,v in e.items() if k!='hash'}),'CHAIN');prev=e['hash']
        check(result['status']=='OK' and result['mode']==MODE and result['tenant_id']==TENANT,'MODE')
        check(verify_artifact(result['report']) and result['execution_allowed'] is False,'REPORT')
        _, rows=load_rows(); latest={}
        for r in sorted(rows,key=lambda x:x['available_at']):
            if utc(r['available_at'])<=utc(result['as_of']):latest[r['raw']['key']]=r
        check(result['provenance']==list(latest.values()) and result['snapshot_hash']==hash_of(result['provenance']),'PIT_PROVENANCE')
        check(result['report']['snapshot']['rows']==[r['raw'] for r in result['provenance']],'SNAPSHOT_BINDING')
        check(result['compute_receipts']==receipts(result['report']),'COMPUTE_RECEIPTS')
        check([a['role'] for a in result['agents']]==list(ROLES) and result['registry_hash']==Skills().hash,'AGENT_ROLES')
        for ev,a in zip([e for e in result['events'] if e['kind']=='AGENT_COMPLETED'],result['agents'],strict=True):
            check(ev['payload']=={'role':a['role'],'hash':hash_of(a)},'AGENT_BINDING')
        return True
    except (ValueError,KeyError,TypeError):return False
