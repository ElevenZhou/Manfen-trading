"""Persistent point-in-time evidence store for fixture and future licensed adapters."""
from __future__ import annotations
import json, sqlite3
from datetime import datetime, timezone
from .core import Refused, hash_of, utc, check
class EvidenceStore:
    def __init__(self,path):
        self.path=str(path)
        with self._db() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS evidence(
              evidence_id TEXT NOT NULL, revision TEXT NOT NULL, security_id TEXT NOT NULL,
              dataset TEXT NOT NULL, observed_at TEXT NOT NULL, available_at TEXT NOT NULL,
              retrieved_at TEXT NOT NULL, payload TEXT NOT NULL, payload_hash TEXT NOT NULL,
              license_ref TEXT NOT NULL, synthetic INTEGER NOT NULL, created_at TEXT NOT NULL,
              PRIMARY KEY(evidence_id,revision))""")
            c.execute("CREATE INDEX IF NOT EXISTS ix_evidence_pit ON evidence(security_id,dataset,available_at)")
    def _db(self):
        c=sqlite3.connect(self.path,timeout=5,isolation_level=None);c.row_factory=sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON");return c
    def put(self,row):
        required={"evidence_id","revision","security_id","dataset","observed_at","available_at","retrieved_at","payload","license_ref","synthetic"}
        check(set(row)>=required,'EVIDENCE_FIELDS')
        observed,available,retrieved=map(utc,(row["observed_at"],row["available_at"],row["retrieved_at"]))
        check(observed<=available<=retrieved,'EVIDENCE_TIME_ORDER')
        payload=json.loads(json.dumps(row["payload"],ensure_ascii=False,allow_nan=False))
        ph=hash_of(payload);now=datetime.now(timezone.utc).isoformat()
        with self._db() as c:
            old=c.execute("SELECT payload_hash FROM evidence WHERE evidence_id=? AND revision=?",(row["evidence_id"],row["revision"])).fetchone()
            if old:
                check(old["payload_hash"]==ph,'EVIDENCE_REVISION_CONFLICT');return False
            c.execute("INSERT INTO evidence VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                (row["evidence_id"],row["revision"],row["security_id"],row["dataset"],observed.isoformat(),available.isoformat(),retrieved.isoformat(),json.dumps(payload,ensure_ascii=False,sort_keys=True),ph,row["license_ref"],int(bool(row["synthetic"])),now))
        return True
    def get_as_of(self,security_id,dataset,as_of):
        cutoff=utc(as_of)
        with self._db() as c:
            rows=c.execute("""SELECT * FROM evidence WHERE security_id=? AND dataset=? AND available_at<=?
                              ORDER BY available_at DESC, retrieved_at DESC, revision DESC""",(security_id,dataset,cutoff.isoformat())).fetchall()
        latest={}
        for r in rows:
            latest.setdefault(r["evidence_id"],r)
        return [self._decode(r) for r in latest.values()]
    def _decode(self,r):
        d=dict(r);d["payload"]=json.loads(d.pop("payload"));d["synthetic"]=bool(d["synthetic"]);return d
    def verify(self):
        with self._db() as c: rows=c.execute("SELECT * FROM evidence ORDER BY evidence_id,revision").fetchall()
        for r in rows:
            check(r["payload_hash"]==hash_of(json.loads(r["payload"])),'EVIDENCE_HASH_MISMATCH')
        return len(rows)
