"""Local immutable report store; no automatic rerun on conflict."""
import sqlite3,json
from .core import *
from .runtime import verify_run
class ReportStore:
    def __init__(self,path):
        self.path=str(path)
        with sqlite3.connect(self.path) as c:c.execute('CREATE TABLE IF NOT EXISTS reports (tenant TEXT,run_id TEXT,hash TEXT,artifact TEXT,PRIMARY KEY(tenant,run_id))')
    def put(self,report):
        check(report['tenant_id']==TENANT and verify_run(report),'INVALID_REPORT')
        with sqlite3.connect(self.path,timeout=5) as c:
            c.execute('BEGIN IMMEDIATE')
            r=c.execute('SELECT hash FROM reports WHERE tenant=? AND run_id=?',(TENANT,report['run_id'])).fetchone()
            if r:
                check(r[0]==report['artifact_hash'],'RUN_CONFLICT');return False
            c.execute('INSERT INTO reports VALUES(?,?,?,?)',(TENANT,report['run_id'],report['artifact_hash'],canonical(report)));return True
    def get(self,id,tenant=TENANT):
        check(tenant==TENANT,'TENANT_DENIED')
        with sqlite3.connect(self.path) as c:r=c.execute('SELECT artifact FROM reports WHERE tenant=? AND run_id=?',(tenant,identifier(id))).fetchone()
        check(r is not None,'NOT_FOUND');value=json.loads(r[0]);check(verify_run(value),'CORRUPT_REPORT');return value
