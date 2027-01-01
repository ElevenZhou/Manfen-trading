"""Durable task state machine with idempotent creation and stale recovery."""
from __future__ import annotations
import json,sqlite3
from datetime import datetime,timezone,timedelta
from .core import check,identifier,utc,hash_of
ALLOWED={"RECEIVED":{"RUNNING","CANCELLED"},"RUNNING":{"SUCCEEDED","FAILED","BLOCKED","CANCELLED"},"FAILED":{"RUNNING"},"BLOCKED":{"RUNNING"},"SUCCEEDED":set(),"CANCELLED":set()}
class TaskStore:
    def __init__(self,path,stale_seconds=300):
        self.path=str(path);self.stale=stale_seconds
        with self.db() as c:c.execute("""CREATE TABLE IF NOT EXISTS tasks(
          task_id TEXT PRIMARY KEY, task_type TEXT NOT NULL, status TEXT NOT NULL,
          payload TEXT NOT NULL, payload_hash TEXT NOT NULL, attempts INTEGER NOT NULL,
          lease_until TEXT, updated_at TEXT NOT NULL, error TEXT)""")
    def db(self):
        c=sqlite3.connect(self.path,timeout=5,isolation_level=None);c.row_factory=sqlite3.Row
        c.execute("PRAGMA synchronous=FULL");return c
    def create(self,task_id,task_type,payload):
        identifier(task_id);ph=hash_of(payload)
        with self.db() as c:
            old=c.execute("SELECT * FROM tasks WHERE task_id=?",(task_id,)).fetchone()
            if old:
                check(old["payload_hash"]==ph,'TASK_ID_CONFLICT');return dict(old)
            now=datetime.now(timezone.utc).isoformat()
            c.execute("INSERT INTO tasks VALUES(?,?,?,?,?,?,?,?,?)",(task_id,task_type,"RECEIVED",json.dumps(payload,sort_keys=True),ph,0,None,now,None))
            return self.get(task_id)
    def get(self,task_id):
        with self.db() as c:r=c.execute("SELECT * FROM tasks WHERE task_id=?",(task_id,)).fetchone()
        check(r is not None,'TASK_NOT_FOUND');d=dict(r);d["payload"]=json.loads(d["payload"]);return d
    def transition(self,task_id,status,error=None):
        with self.db() as c:
            r=c.execute("SELECT status FROM tasks WHERE task_id=?",(task_id,)).fetchone();check(r is not None,'TASK_NOT_FOUND')
            check(status in ALLOWED[r["status"]],'INVALID_TASK_TRANSITION')
            now=datetime.now(timezone.utc).isoformat();c.execute("UPDATE tasks SET status=?,error=?,updated_at=?,lease_until=NULL WHERE task_id=?",(status,error,now,task_id))
        return self.get(task_id)
    def lease(self,task_id,seconds=None):
        seconds=self.stale if seconds is None else seconds;check(seconds>0,'INVALID_LEASE')
        with self.db() as c:
            r=c.execute("SELECT * FROM tasks WHERE task_id=?",(task_id,)).fetchone();check(r is not None,'TASK_NOT_FOUND')
            check(r["status"] in ("RECEIVED","FAILED","BLOCKED"),'TASK_NOT_LEASABLE')
            now=datetime.now(timezone.utc);lease=(now+timedelta(seconds=seconds)).isoformat()
            c.execute("UPDATE tasks SET status='RUNNING',attempts=attempts+1,lease_until=?,updated_at=? WHERE task_id=?",(lease,now.isoformat(),task_id))
        return self.get(task_id)
    def recover_stale(self,now=None):
        now=utc(now or datetime.now(timezone.utc))
        with self.db() as c:
            rows=c.execute("SELECT task_id FROM tasks WHERE status='RUNNING' AND lease_until<?",(now.isoformat(),)).fetchall()
            for r in rows:c.execute("UPDATE tasks SET status='FAILED',error='LEASE_EXPIRED',lease_until=NULL,updated_at=? WHERE task_id=?",(now.isoformat(),r["task_id"]))
        return [r["task_id"] for r in rows]
