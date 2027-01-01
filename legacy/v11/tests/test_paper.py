import unittest,sys,dataclasses,concurrent.futures,math
sys.path.insert(0,'src')
from agent_os import *
T='2026-01-01T12:00:00+00:00'; E='2026-01-01T12:00:20+00:00'
class Tests(unittest.TestCase):
    def setUp(self):
        self.os=PaperOS(); self.i=Intent('paper:demo','DEMO','BUY',10,'11',T,'fixture-e1','req-1')
    def approve(self,i=None): return self.os.approve(i or self.i,T,E,'10',human_confirmed=True)
    def reject(self,i,reason): 
        with self.assertRaisesRegex(ValueError,reason):self.approve(i)
    def test_human(self):
        with self.assertRaisesRegex(ValueError,'HUMAN_GATE'):self.os.approve(self.i,T,E,'10')
    def test_fill(self):
        g=self.approve(); self.os.execute(self.i,g,T,'10');self.assertEqual(self.os.cash,Decimal('9899.90'));self.assertEqual(self.os.pos,10);self.assertTrue(self.os.verify_journal())
    def test_live(self):self.reject(dataclasses.replace(self.i,account='live:demo'),'PAPER')
    def test_symbol(self):self.reject(dataclasses.replace(self.i,symbol='REAL'),'PAPER')
    def test_qty(self):self.reject(dataclasses.replace(self.i,qty=True),'BAD_ORDER')
    def test_short(self):self.reject(dataclasses.replace(self.i,side='SELL',limit='9'),'NO_SHORT')
    def test_limit(self):self.reject(dataclasses.replace(self.i,limit='9'),'LIMIT')
    def test_nonfinite(self):self.reject(dataclasses.replace(self.i,limit='NaN'),'NONFINITE')
    def test_stale(self):self.reject(dataclasses.replace(self.i,quote_at='2026-01-01T11:59:00+00:00'),'STALE')
    def test_future(self):self.reject(dataclasses.replace(self.i,quote_at=E),'STALE')
    def test_cash(self):
        self.os=PaperOS('50'); self.reject(self.i,'CASH_OR_EXPOSURE')
    def test_exposure(self):
        self.os=PaperOS('200'); self.reject(self.i,'CASH_OR_EXPOSURE')
    def test_tamper(self):
        g=self.approve()
        with self.assertRaisesRegex(ValueError,'TAMPER'):self.os.execute(dataclasses.replace(self.i,qty=11),g,T,'10')
    def test_expiry(self):
        g=self.approve()
        with self.assertRaisesRegex(ValueError,'EXPIRED'):self.os.execute(self.i,g,E,'10')
    def test_duplicate(self):
        g=self.approve();self.os.execute(self.i,g,T,'10')
        with self.assertRaisesRegex(ValueError,'DUPLICATE'):self.os.execute(self.i,g,T,'10')
    def test_concurrent(self):
        g=self.approve()
        def run(_):
            try:self.os.execute(self.i,g,T,'10');return 1
            except ValueError:return 0
        with concurrent.futures.ThreadPoolExecutor(2) as e:self.assertEqual(sum(e.map(run,range(2))),1)
    def test_reconcile(self):
        g=self.approve();self.assertFalse(self.os.reconcile('1',0))
        with self.assertRaisesRegex(ValueError,'HALTED'):self.os.execute(self.i,g,T,'10')
    def test_journal(self):
        self.approve();self.os.journal[0]['payload']['nonce']='bad';self.assertFalse(self.os.verify_journal())
    def test_pit(self):
        a=Observation('a','DEMO',T,T,'1');b=Observation('b','DEMO',E,T,'2');self.assertEqual(point_in_time([a,b],T),[a])
    def test_dcf(self):
        self.assertGreater(dcf([10,11],.10,.02,0,1),dcf([10,11],.12,.02,0,1))
        with self.assertRaises(ValueError):dcf([10],.02,.02,0,1)
        with self.assertRaises(ValueError):dcf([math.nan],.1,.02,0,1)
    def test_replay(self):
        bars=[dict(timestamp=f'2026-01-0{k+1}T00:00:00+00:00',open=10+k,close=10+k) for k in range(4)]
        r=replay(bars);self.assertEqual(r['fills'][0]['fill_at'],bars[2]['timestamp']);self.assertEqual(r['fills'][0]['price'],12)
        bars[2]['close']=1000;self.assertEqual(replay(bars)['fills'][0],r['fills'][0])
    def test_invalid_bars(self):
        b=dict(timestamp=T,open=10,close=11)
        with self.assertRaisesRegex(ValueError,'BAR_ORDER'):replay([b,b])
if __name__=='__main__':unittest.main()
