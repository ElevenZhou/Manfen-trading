import argparse,asyncio,tempfile
from pathlib import Path
from .core import *
from .runtime import AgentRuntime,verify_run,markdown
from .data import quote,QUOTE_TIME
from .risk import POLICY
from .oms import OMS
def intent(id='demo-order',qty=10,side='BUY',limit='80.00',qid='q-demo-1',now=QUOTE_TIME):
    q=quote(qid,now)
    return dict(account_id=ACCOUNT,symbol=SYMBOL,side=side,quantity=qty,limit_price=limit,quote_id=qid,request_id=id,evidence_id=q['sha256'],policy_version=POLICY)
def main():
    p=argparse.ArgumentParser(description='Offline synthetic demo only')
    p.add_argument('--out',type=Path,default=Path('output'))
    p.add_argument('--confirm-demo',action='store_true',help='Explicitly approve the separate fictional trade exercise')
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    report=asyncio.run(AgentRuntime().run('2026-12-29T15:00:00+00:00'))
    check(verify_run(report),'REPORT_FAILED')
    (a.out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));(a.out/'report.md').write_text(markdown(report['report']))
    with tempfile.TemporaryDirectory() as d:
        o=OMS(Path(d)/'demo.sqlite');i=intent();proposal=o.propose(i,QUOTE_TIME)
        result={'mode':MODE,'proposal':proposal,'report_execution_allowed':False}
        if a.confirm_demo:
            g=o.approve(i['request_id'],QUOTE_TIME,human_confirmed=True)
            result['fill']=o.execute(i['request_id'],g,QUOTE_TIME);result['reconciled']=o.reconcile(QUOTE_TIME)
        result['account']=o.snapshot();result['events']=o.events()
    (a.out/'paper.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps({'report':report['status'],'agents':len(report['agents']),'valuation':next(e['value'] for e in report['report']['evidence'] if e['id']=='dcf_base'),'paper':result['account'],'reconciled':result.get('reconciled')},ensure_ascii=False))
if __name__=='__main__':main()
