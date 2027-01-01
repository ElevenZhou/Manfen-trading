from dataclasses import replace
from datetime import datetime, timezone, timedelta
import unittest
from contracts import *
from cost_model import calculate, SCENARIOS

NOW=datetime(2026,12,29,15,0,2,tzinfo=timezone.utc)
Q=Query(Dataset.QUOTE,"mock-us",NOW,Feed.MOCK,Purpose.INTERNAL_RESEARCH,"tenant1","user1","request1",max_lag_seconds=10)
L=License("mock-only","1","mock",frozenset({Dataset.QUOTE}),frozenset({Feed.MOCK}),frozenset({Purpose.INTERNAL_RESEARCH}),"tenant1",NOW-timedelta(days=1),NOW+timedelta(days=1),approved=True)
E=Evidence("fixture-1",Dataset.QUOTE,"mock-us","mock","fixture-1",Feed.MOCK,NOW-timedelta(seconds=2),NOW-timedelta(seconds=2),NOW-timedelta(seconds=1),"1","USD",{"price":"100.00","price_kind":"mock"},"mock-only","1","tenant1")
class TestGateway(unittest.IsolatedAsyncioTestCase):
    def gateway(self,e=E,ls=(L,)):
        p=MockProvider(e)
        return OfflineGateway((p,),ls,NOW),p

    async def test_mock_ok(self):
        g,p=self.gateway()
        self.assertEqual(await g.fetch(Q),E)
        self.assertEqual(g.render(Q,E),E)
        self.assertEqual(p.calls,1)

    async def test_missing_license_no_fetch(self):
        g,p=self.gateway(ls=())
        with self.assertRaises(Denied): await g.fetch(Q)
        self.assertEqual(p.calls,0)

    async def test_expired_no_fetch(self):
        g,p=self.gateway(ls=(replace(L,expires_at=NOW),))
        with self.assertRaises(Denied): await g.fetch(Q)
        self.assertEqual(p.calls,0)

    async def test_revoked_no_fetch(self):
        g,p=self.gateway(ls=(replace(L,revoked=True),))
        with self.assertRaises(Denied): await g.fetch(Q)
        self.assertEqual(p.calls,0)

    async def test_cross_tenant_no_fetch(self):
        g,p=self.gateway()
        with self.assertRaises(Denied): await g.fetch(replace(Q,tenant_id="other"))
        self.assertEqual(p.calls,0)

    async def test_display_or_export_no_fetch(self):
        g,p=self.gateway()
        for use in (Purpose.CONTROLLED_DISPLAY,Purpose.EXPORT,Purpose.AI_TRAINING):
            with self.assertRaises(Denied): await g.fetch(replace(Q,purpose=use))
        self.assertEqual(p.calls,0)

    async def test_no_real_feed(self):
        g,p=self.gateway()
        with self.assertRaises(Denied): await g.fetch(replace(Q,feed=Feed.SIP))
        self.assertEqual(p.calls,0)

    async def test_future_info(self):
        t=NOW+timedelta(seconds=1)
        g,_=self.gateway(replace(E,event_at=t,available_at=t,ingested_at=t))
        with self.assertRaises(InvalidData): await g.fetch(Q)

    async def test_stale(self):
        t=NOW-timedelta(hours=1)
        g,_=self.gateway(replace(E,event_at=t,available_at=t))
        with self.assertRaises(InvalidData): await g.fetch(Q)

    async def test_invalid_nan(self):
        g,_=self.gateway(replace(E,payload={"price":"NaN","price_kind":"mock"}))
        with self.assertRaises(InvalidData): await g.fetch(Q)

    async def test_wrong_source(self):
        g,_=self.gateway(replace(E,provider="unapproved"))
        with self.assertRaises(InvalidData): await g.fetch(Q)

    async def test_mismatched_license(self):
        g,_=self.gateway(replace(E,license_version="0"))
        with self.assertRaises(InvalidData): await g.fetch(Q)

    async def test_non_synthetic(self):
        g,_=self.gateway(replace(E,is_synthetic=False))
        with self.assertRaises(InvalidData): await g.fetch(Q)

    async def test_revocation_at_render(self):
        g,_=self.gateway()
        e=await g.fetch(Q)
        g.licenses=(replace(L,revoked=True),)
        with self.assertRaises(Denied): g.render(Q,e)

class TestCost(unittest.TestCase):
    def test_scenarios(self):
        out=[calculate(*s) for s in SCENARIOS]
        self.assertEqual([x["subtotal_before_unknown_usd"] for x in out],[224,798,1598,4398])
        self.assertEqual([x["sentiment_calls_month"] for x in out],[0,13860,55440,231000])
        self.assertEqual([x["cold_quote_credits_month"] for x in out],[264,2640,26400,264000])
        self.assertTrue(all(x["ws_under_70pct"] for x in out))
        self.assertIsNone(out[-1]["unknown_contract_exchange_news_and_non_display_fees_usd"])

    def test_sensitivity(self):
        self.assertEqual(calculate(*SCENARIOS[-1],hit=.5)["cold_quote_credits_month"],2640000)

if __name__=="__main__": unittest.main()
