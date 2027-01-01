import json
import os
from contextlib import contextmanager
import sqlite3
import uuid
from pathlib import Path
from datetime import datetime, timezone
from .evidence import canonical

class Store:
    """Tenant + subject scoped, immutable insert-only via API. SQLite owner can rewrite disk."""
    def __init__(self,path):
        self.path=Path(path)
        self.path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        try:
            fd=os.open(self.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
            os.close(fd)
        except FileExistsError:
            pass
        if os.name=="posix" and self.path.stat().st_mode & 0o077:
            raise PermissionError("DB file must not be group/world accessible (chmod 600)")
        with self.conn() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS reports (
              id TEXT PRIMARY KEY, tenant TEXT NOT NULL, subject TEXT NOT NULL,
              request_key TEXT NOT NULL, created_at TEXT NOT NULL, artifact TEXT NOT NULL,
              UNIQUE(tenant,subject,request_key))""")
            c.execute("""CREATE TRIGGER IF NOT EXISTS no_report_update BEFORE UPDATE ON reports
                BEGIN SELECT RAISE(ABORT,'append only'); END""")
            c.execute("""CREATE TRIGGER IF NOT EXISTS no_report_delete BEFORE DELETE ON reports
                BEGIN SELECT RAISE(ABORT,'append only'); END""")
    @contextmanager
    def conn(self):
        c=sqlite3.connect(self.path,timeout=5)
        try:
            with c:
                yield c
        finally:
            c.close()
    def add(self,principal,artifact,request_key):
        rid=uuid.uuid4().hex
        created=datetime.now(timezone.utc).isoformat()
        with self.conn() as c:
            c.execute("INSERT OR IGNORE INTO reports VALUES (?,?,?,?,?,?)",
                      (rid,principal.tenant,principal.subject,request_key,created,canonical(artifact)))
            row=c.execute("SELECT id,created_at,artifact FROM reports WHERE tenant=? AND subject=? AND request_key=?",
                (principal.tenant,principal.subject,request_key)).fetchone()
        return {"id":row[0],"created_at":row[1],"report":json.loads(row[2])}
    def get(self,principal,rid):
        with self.conn() as c:
            row=c.execute("SELECT id,created_at,artifact FROM reports WHERE tenant=? AND subject=? AND id=?",
                (principal.tenant,principal.subject,rid)).fetchone()
        if row is None: raise LookupError("report not found")
        return {"id":row[0],"created_at":row[1],"report":json.loads(row[2])}
    def list(self,principal,limit):
        with self.conn() as c:
            rows=c.execute("SELECT id,created_at,artifact FROM reports WHERE tenant=? AND subject=? ORDER BY created_at DESC LIMIT ?",
                (principal.tenant,principal.subject,limit)).fetchall()
        return [{"id":rid,"created_at":t,"symbol":json.loads(raw)["symbol"],"as_of":json.loads(raw)["as_of"],"artifact_hash":json.loads(raw)["artifact_hash"]} for rid,t,raw in rows]
