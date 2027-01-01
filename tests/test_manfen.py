import asyncio,copy,concurrent.futures,sqlite3,tempfile,unittest
from pathlib import Path
from datetime import timedelta
from manfen.core import *
from manfen.data import Gateway,quote,QUOTE_TIME,load_rows
from manfen.runtime import AgentRuntime,Skills,verify_run
from manfen.oms import OMS
from manfen.demo import intent
from manfen.store import ReportStore
from engine.compute import dcf
from engine.research import verify_artifact
T=QUOTE_TIME
def later(s):return ts(utc(T)+timedelta(seconds=s))
class DataRuntime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result=asyncio.run(AgentRuntime().run(T))
    def test_pit(self):
        snap=asyncio.run(Gateway(T).snapshot())
        self.assertEqual(next(x['value'] for x in snap['observations'] if x['raw']['key']=='price'),80)
        self.assertTrue(all(utc(x['available_at'])<=utc(T) for x in snap['observations']))
    def test_date_precision(self):
        snap=asyncio.run(Gateway('2026-12-24T12:00:00+00:00').snapshot())
        self.assertFalse(any(x['raw']['key']=='price' for x in snap['observations']))
    def test_later_revision(self):
        snap=asyncio.run(Gateway('2027-01-28T00:00:00+00:00').snapshot())
        self.assertEqual(next(x['value'] for x in snap['observations'] if x['raw']['key']=='price'),95)
    def test_tenant(self):
        with self.assertRaisesRegex(Refused,'TENANT'):Gateway(T,'foreign')
    def test_symbol(self):
        with self.assertRaisesRegex(Refused,'DEMO'):asyncio.run(Gateway(T).snapshot('REAL'))
    def test_naive(self):
        with self.assertRaisesRegex(Refused,'TIMEZONE'):Gateway('2026-12-29T15:00:00')
    def test_early(self):
        r=asyncio.run(AgentRuntime().run('2026-01-01T00:00:00+00:00'))
        self.assertEqual(r['status'],'BLOCKED');self.assertFalse(r['execution_allowed'])
    def test_report(self):
        self.assertTrue(verify_run(self.result));self.assertTrue(verify_artifact(self.result['report']))
        self.assertEqual(len(self.result['agents']),6);self.assertEqual(len(self.result['report']['sections']),13)
        self.assertFalse(self.result['execution_allowed'])
    def test_replay(self):self.assertEqual(self.result,asyncio.run(AgentRuntime().run(T)))
    def test_tamper(self):
        r=copy.deepcopy(self.result);r['events'][0]['kind']='BAD';self.assertFalse(verify_run(r))
    def test_rehashed_provenance(self):
        r=copy.deepcopy(self.result);r['provenance'][0]['value']=999
        r['artifact_hash']=hash_of({k:v for k,v in r.items() if k!='artifact_hash'})
        self.assertFalse(verify_run(r))
    def test_receipt(self):
        r=copy.deepcopy(self.result);self.assertGreater(len(r['compute_receipts']),10)
        r['compute_receipts'][0]['output']=999
        r['artifact_hash']=hash_of({k:v for k,v in r.items() if k!='artifact_hash'})
        self.assertFalse(verify_run(r))
    def test_scope(self):
        for role in Skills().by_role:
            for tool in ('human.approve','paper.execute','shell','remote_mcp'):
                with self.assertRaisesRegex(Refused,'SCOPE'):Skills().permit(role,tool)
    def test_budget(self):
        with self.assertRaisesRegex(Refused,'BUDGET'):AgentRuntime(max_parallel=99)
    def test_dcf_gold(self):
        self.assertAlmostEqual(dcf(100,0,.10,.02,10,10,1)['price'],(100/1.1+102/.08/1.1-10)/10)
    def test_dcf_invalid(self):
        with self.assertRaises(ValueError):dcf(100,0,.02,.02,0,10)
    def test_report_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'reports.db';s=ReportStore(p);self.assertTrue(s.put(self.result));self.assertFalse(s.put(self.result))
            self.assertEqual(ReportStore(p).get('research-demo'),self.result)
            with self.assertRaisesRegex(Refused,'TENANT'):s.get('research-demo','other')
            other=asyncio.run(AgentRuntime().run(later(1)))
            with self.assertRaisesRegex(Refused,'CONFLICT'):s.put(other)
class Orders(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)/'paper.db';self.o=OMS(self.path);self.i=intent()
    def grant(self):
        self.o.propose(self.i,T);return self.o.approve('demo-order',T,human_confirmed=True)
    def fill(self):return self.o.execute('demo-order',self.grant(),T)
    def reject(self,**kwargs):
        with self.assertRaises(Refused):self.o.propose(dict(self.i,**kwargs),T)
    def test_real_account(self):self.reject(account_id='live:demo')
    def test_real_symbol(self):self.reject(symbol='REAL')
    def test_bool_qty(self):self.reject(quantity=True)
    def test_unknown_field(self):self.reject(api_key='x')
    def test_nan(self):self.reject(limit_price='NaN')
    def test_limit(self):self.reject(limit_price='79.99')
    def test_exposure(self):self.reject(quantity=100)
    def test_short(self):self.reject(side='SELL')
    def test_quote_evidence(self):self.reject(evidence_id='fake')
    def test_future(self):
        with self.assertRaisesRegex(Refused,'STALE_OR_FUTURE'):quote('q-demo-2',T)
    def test_old(self):
        with self.assertRaisesRegex(Refused,'STALE_OR_FUTURE'):self.o.propose(self.i,later(31))
    def test_no_human(self):
        self.o.propose(self.i,T)
        with self.assertRaisesRegex(Refused,'HUMAN'):self.o.approve('demo-order',T)
    def test_no_grant(self):
        self.o.propose(self.i,T)
        with self.assertRaisesRegex(Refused,'INVALID_STATE'):self.o.execute('demo-order',{},T)
    def test_duplicate(self):
        self.o.propose(self.i,T)
        with self.assertRaisesRegex(Refused,'DUPLICATE'):self.o.propose(self.i,T)
    def test_grant_tamper(self):
        g=self.grant();g['nonce']='bad'
        with self.assertRaisesRegex(Refused,'GRANT_MISMATCH'):self.o.execute('demo-order',g,T)
    def test_intent_tamper(self):
        g=self.grant()
        with sqlite3.connect(self.path) as c:c.execute('UPDATE orders SET intent=?',(canonical(dict(self.i,quantity=11)),))
        with self.assertRaisesRegex(Refused,'INTENT_TAMPER'):self.o.execute('demo-order',g,T)
    def test_expiry(self):
        g=self.grant()
        with self.assertRaisesRegex(Refused,'EXPIRED'):self.o.execute('demo-order',g,later(30))
    def test_reopen_fill(self):
        g=self.grant();o=OMS(self.path);f=o.execute('demo-order',g,T)
        self.assertEqual(f['cash'],'9199.90');self.assertEqual(f['position'],10);self.assertTrue(o.reconcile(T))
        self.assertEqual(OMS(self.path).snapshot()['position'],10)
    def test_concurrent(self):
        g=self.grant()
        def f(_):
            try:OMS(self.path).execute('demo-order',g,T);return 1
            except Refused:return 0
        with concurrent.futures.ThreadPoolExecutor(4) as pool:self.assertEqual(sum(pool.map(f,range(4))),1)
        self.assertEqual(self.o.snapshot()['position'],10)
    def test_duplicate_execute(self):
        g=self.grant();self.o.execute('demo-order',g,T)
        with self.assertRaisesRegex(Refused,'INVALID_STATE'):self.o.execute('demo-order',g,T)
    def test_halt(self):
        g=self.grant();self.o.halt(T)
        with self.assertRaisesRegex(Refused,'HALTED'):self.o.execute('demo-order',g,T)
    def test_reconcile_tamper(self):
        self.fill()
        with sqlite3.connect(self.path) as c:c.execute("UPDATE account SET cash='1'")
        self.assertFalse(self.o.reconcile(T));self.assertTrue(OMS(self.path).snapshot()['halted'])
    def test_chain_tamper(self):
        self.fill()
        with sqlite3.connect(self.path) as c:c.execute("UPDATE events SET hash='bad' WHERE seq=1")
        self.assertFalse(self.o.reconcile(T))
    def test_clock_rewind(self):
        self.o.propose(self.i,later(1))
        with self.assertRaisesRegex(Refused,'CLOCK_REWIND'):self.o.approve('demo-order',T,human_confirmed=True)
    def test_cash_guard_direct(self):
        with sqlite3.connect(self.path) as c:c.execute("UPDATE account SET cash='1'")
        with self.assertRaisesRegex(Refused,'INSUFFICIENT_CASH'):self.o.propose(self.i,T)
    def test_recheck_after_approval(self):
        g=self.grant()
        with sqlite3.connect(self.path) as c:c.execute("UPDATE account SET cash='1'")
        with self.assertRaisesRegex(Refused,'INSUFFICIENT_CASH'):self.o.execute('demo-order',g,T)
        self.assertEqual(self.o.snapshot()['position'],0)
    def test_atomic_rollback(self):
        from unittest.mock import patch
        g=self.grant()
        with patch.object(self.o,'event',side_effect=RuntimeError('injected crash')):
            with self.assertRaises(RuntimeError):self.o.execute('demo-order',g,T)
        self.assertEqual(OMS(self.path).snapshot()['cash'],'10000.00')
        self.assertEqual(OMS(self.path).execute('demo-order',g,T)['position'],10)
    def test_sell(self):
        self.fill();i=intent('sell-demo',10,'SELL','80.00')
        self.o.propose(i,T);g=self.o.approve('sell-demo',T,human_confirmed=True);self.o.execute('sell-demo',g,T)
        self.assertEqual(self.o.snapshot()['cash'],'9999.80');self.assertTrue(self.o.reconcile(T))
