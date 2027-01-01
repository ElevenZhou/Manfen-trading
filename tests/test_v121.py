import copy,sqlite3,tempfile,unittest
from pathlib import Path
from datetime import datetime,timezone,timedelta
from manfen.core import Refused,hash_of
from manfen.evidence_store import EvidenceStore
from manfen.task_store import TaskStore
from manfen.audit import AuditLog
from manfen.oms import OMS
from manfen.demo import intent
T='2026-12-29T15:00:00+00:00'
class Evidence(unittest.TestCase):
 def setUp(self):self.d=tempfile.TemporaryDirectory();self.s=EvidenceStore(Path(self.d.name)/'e.db')
 def row(self,rev='1',available=T,payload=None):
  return dict(evidence_id='e1',revision=rev,security_id='DEMO',dataset='QUOTE',observed_at=available,available_at=available,retrieved_at=available,payload=payload or {'price':'80'},license_ref='fixture-only:1',synthetic=True)
 def test_put_pit_and_revision(self):
  self.assertTrue(self.s.put(self.row()));self.assertFalse(self.s.put(self.row()))
  self.assertEqual(len(self.s.get_as_of('DEMO','QUOTE',T)),1);self.assertEqual(self.s.verify(),1)
  self.assertTrue(self.s.put(self.row('2',T,{'price':'81'})));self.assertEqual(self.s.get_as_of('DEMO','QUOTE',T)[0]['payload']['price'],'81')
 def test_conflict_and_time(self):
  self.s.put(self.row())
  with self.assertRaisesRegex(Refused,'CONFLICT'):self.s.put(self.row('1',payload={'price':'99'}))
  bad=self.row('3',available='2026-12-30T00:00:00+00:00');bad['observed_at']='2026-12-31T00:00:00+00:00'
  with self.assertRaisesRegex(Refused,'TIME_ORDER'):self.s.put(bad)
 def test_tamper(self):
  self.s.put(self.row())
  with sqlite3.connect(self.s.path) as c:c.execute("UPDATE evidence SET payload='{}'")
  with self.assertRaisesRegex(Refused,'HASH'):self.s.verify()
class Tasks(unittest.TestCase):
 def setUp(self):self.d=tempfile.TemporaryDirectory();self.s=TaskStore(Path(self.d.name)/'t.db',stale_seconds=1)
 def test_idempotency_and_lifecycle(self):
  self.assertEqual(self.s.create('r1','research',{'x':1})['status'],'RECEIVED')
  self.assertEqual(self.s.create('r1','research',{'x':1})['task_id'],'r1')
  with self.assertRaisesRegex(Refused,'CONFLICT'):self.s.create('r1','research',{'x':2})
  self.s.lease('r1',1);self.s.transition('r1','SUCCEEDED');self.assertEqual(self.s.get('r1')['status'],'SUCCEEDED')
 def test_recover_stale(self):
  self.s.create('r2','research',{});self.s.lease('r2',1)
  with sqlite3.connect(self.s.path) as c:c.execute("UPDATE tasks SET lease_until='2000-01-01T00:00:00+00:00'")
  self.assertEqual(self.s.recover_stale(T),['r2']);self.assertEqual(self.s.get('r2')['error'],'LEASE_EXPIRED')
 def test_invalid_transition(self):
  self.s.create('r3','research',{});self.s.transition('r3','CANCELLED')
  with self.assertRaisesRegex(Refused,'TRANSITION'):self.s.transition('r3','RUNNING')
class Audit(unittest.TestCase):
 def test_chain_and_oms(self):
  d=tempfile.TemporaryDirectory();a=AuditLog(Path(d.name)/'a.db');a.record('system','TEST','ACCEPTED',{'x':1});a.record('system','TEST','REFUSED',{'why':'x'});self.assertEqual(a.verify(),2)
  with sqlite3.connect(a.path) as c:c.execute("UPDATE audit_events SET outcome='ACCEPTED' WHERE seq=2")
  with self.assertRaisesRegex(Refused,'TAMPER'):a.verify()
 def test_oms_audit_atomic(self):
  d=tempfile.TemporaryDirectory();o=OMS(Path(d.name)/'o.db');i=intent();o.propose(i,T);g=o.approve(i['request_id'],T,human_confirmed=True);o.execute(i['request_id'],g,T)
  self.assertEqual(o.audit.verify(),3);self.assertEqual([x['action'] for x in o.audit.list()],['ORDER_PROPOSED','ORDER_APPROVED','ORDER_FILLED'])
if __name__=='__main__':unittest.main()
