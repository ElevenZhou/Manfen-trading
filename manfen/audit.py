"""Append-only risk and system audit chain."""
from __future__ import annotations
import json,sqlite3
from datetime import datetime,timezone
from .core import canonical,hash_of,check
class AuditLog:
    def __init__(self,path):
        self.path=str(path)
        with sqlite3.connect(self.path) as c:c.execute("""CREATE TABLE IF NOT EXISTS audit_events(
          seq INTEGER PRIMARY KEY, at TEXT NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL,
          outcome TEXT NOT NULL, payload TEXT NOT NULL, prev_hash TEXT NOT NULL, event_hash TEXT NOT NULL)""")
    def record(self,actor,action,outcome,payload):
        with sqlite3.connect(self.path,timeout=5,isolation_level=None) as c:
            c.execute("BEGIN IMMEDIATE");r=c.execute("SELECT seq,event_hash FROM audit_events ORDER BY seq DESC LIMIT 1").fetchone()
            body={"seq":(r[0]+1 if r else 1),"at":datetime.now(timezone.utc).isoformat(),"actor":actor,"action":action,"outcome":outcome,"payload":payload,"prev_hash":r[1] if r else "GENESIS"}
            h=hash_of(body);c.execute("INSERT INTO audit_events VALUES(?,?,?,?,?,?,?,?)",(body["seq"],body["at"],actor,action,outcome,canonical(payload),body["prev_hash"],h));c.commit();return dict(body,event_hash=h)
    def verify(self):
        with sqlite3.connect(self.path) as c:rows=c.execute("SELECT * FROM audit_events ORDER BY seq").fetchall()
        prev="GENESIS"
        for r in rows:
            body={"seq":r[0],"at":r[1],"actor":r[2],"action":r[3],"outcome":r[4],"payload":json.loads(r[5]),"prev_hash":r[6]}
            check(r[7]==hash_of(body) and r[6]==prev,'AUDIT_CHAIN_TAMPER');prev=r[7]
        return len(rows)
    def list(self):
        with sqlite3.connect(self.path) as c:rows=c.execute("SELECT * FROM audit_events ORDER BY seq").fetchall()
        return [dict(seq=r[0],at=r[1],actor=r[2],action=r[3],outcome=r[4],payload=json.loads(r[5]),prev_hash=r[6],event_hash=r[7]) for r in rows]
