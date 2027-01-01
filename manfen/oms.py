"""Single simulated local tenant, transactional SQLite ledger. No broker or network."""
import sqlite3,hmac,secrets
from contextlib import contextmanager
from datetime import timedelta
from .core import *
from .data import quote
from .risk import evaluate,validate_intent,POLICY
from .audit import AuditLog
class OMS:
    def __init__(self,path):
        self.path=str(path)
        self.audit=AuditLog(self.path)
        check(self.path!=':memory:','PERSISTENT_PATH_REQUIRED')
        with self.tx() as c:
            c.execute('CREATE TABLE IF NOT EXISTS account (id TEXT PRIMARY KEY,cash TEXT NOT NULL,pos INTEGER NOT NULL,halted INTEGER NOT NULL,last_time TEXT,secret TEXT NOT NULL)')
            c.execute('CREATE TABLE IF NOT EXISTS orders (id TEXT PRIMARY KEY,intent TEXT NOT NULL,status TEXT NOT NULL,grant TEXT,nonce TEXT UNIQUE,fill TEXT)')
            c.execute('CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY, body TEXT NOT NULL, hash TEXT NOT NULL)')
            c.execute('INSERT OR IGNORE INTO account VALUES (?,?,?,?,?,?)',(ACCOUNT,'10000.00',0,0,None,secrets.token_hex(32)))
    @contextmanager
    def tx(self):
        c=sqlite3.connect(self.path,timeout=5,isolation_level=None);c.row_factory=sqlite3.Row
        try:
            c.execute('PRAGMA synchronous=FULL');c.execute('BEGIN IMMEDIATE');yield c;c.commit()
        except BaseException:c.rollback();raise
        finally:c.close()
    def account(self,c):
        a=c.execute('SELECT * FROM account WHERE id=?',(ACCOUNT,)).fetchone()
        check(a is not None,'MISSING_ACCOUNT');return a
    def tick(self,c,now):
        t=ts(now);a=self.account(c)
        check(a['last_time'] is None or utc(t)>=utc(a['last_time']),'CLOCK_REWIND')
        c.execute('UPDATE account SET last_time=? WHERE id=?',(t,ACCOUNT));return self.account(c)
    def event(self,c,kind,payload,now):
        p=c.execute('SELECT seq,hash FROM events ORDER BY seq DESC LIMIT 1').fetchone()
        body=dict(seq=p['seq']+1 if p else 1,prev=p['hash'] if p else 'GENESIS',kind=kind,at=ts(now),tenant=TENANT,payload=payload)
        h=hash_of(body);c.execute('INSERT INTO events VALUES(?,?,?)',(body['seq'],canonical(body),h));return dict(body,hash=h)
    def row(self,c,id):
        r=c.execute('SELECT * FROM orders WHERE id=?',(identifier(id),)).fetchone();check(r is not None,'ORDER_NOT_FOUND');return r
    def risk(self,c,i,now):
        a=self.account(c);q=quote(i['quote_id'],now)
        return evaluate(i,q,cents(a['cash']),a['pos'],bool(a['halted']))
    def propose(self,i,now):
        validate_intent(i)
        with self.tx() as c:
            self.tick(c,now); self.risk(c,i,now)
            check(c.execute('SELECT 1 FROM orders WHERE id=?',(i['request_id'],)).fetchone() is None,'DUPLICATE_REQUEST')
            c.execute('INSERT INTO orders(id,intent,status) VALUES(?,?,?)',(i['request_id'],canonical(i),'AWAITING_HUMAN'))
            self._audit_in_tx(c,'paper-user','ORDER_PROPOSED','ACCEPTED',{'request_id':i['request_id'],'intent_hash':hash_of(i)})
            self.event(c,'PROPOSED',{'id':i['request_id'],'intent_hash':hash_of(i)},now)
            return {'status':'AWAITING_HUMAN','id':i['request_id']}
    def _audit_in_tx(self,c,actor,action,outcome,payload):
        r=c.execute("SELECT seq,event_hash FROM audit_events ORDER BY seq DESC LIMIT 1").fetchone()
        body={"seq":(r["seq"]+1 if r else 1),"at":__import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),"actor":actor,"action":action,"outcome":outcome,"payload":payload,"prev_hash":r["event_hash"] if r else "GENESIS"}
        c.execute("INSERT INTO audit_events VALUES(?,?,?,?,?,?,?,?)",(body["seq"],body["at"],actor,action,outcome,canonical(payload),body["prev_hash"],hash_of(body)))
    def sign(self,a,body):return hmac.new(bytes.fromhex(a['secret']),canonical(body).encode(),'sha256').hexdigest()
    def approve(self,id,now,*,human_confirmed=False,actor='demo-human'):
        check(human_confirmed is True and actor=='demo-human','HUMAN_REQUIRED')
        with self.tx() as c:
            a=self.tick(c,now);r=self.row(c,id);check(r['status']=='AWAITING_HUMAN','INVALID_STATE')
            i=json.loads(r['intent']);self.risk(c,i,now)
            body=dict(intent_hash=hash_of(i),account_id=ACCOUNT,nonce=secrets.token_hex(16),issued_at=ts(now),expires_at=ts(utc(now)+timedelta(seconds=30)),approved_by=actor,policy_version=POLICY)
            grant=dict(body,signature=self.sign(a,body));c.execute('UPDATE orders SET status=?,grant=?,nonce=? WHERE id=?',('GRANTED',canonical(grant),grant['nonce'],id))
            self._audit_in_tx(c,actor,'ORDER_APPROVED','ACCEPTED',{'request_id':id,'intent_hash':grant['intent_hash']})
            self.event(c,'GRANTED',{'id':id,'grant_hash':hash_of(grant)},now);return grant
    def execute(self,id,grant,now):
        with self.tx() as c:
            a=self.tick(c,now);r=self.row(c,id);check(r['status']=='GRANTED','INVALID_STATE')
            check(isinstance(grant,dict) and canonical(grant)==r['grant'],'GRANT_MISMATCH')
            body={k:v for k,v in grant.items() if k!='signature'}
            check(hmac.compare_digest(grant['signature'],self.sign(a,body)),'SIGNATURE')
            i=json.loads(r['intent']);check(grant['intent_hash']==hash_of(i) and grant['account_id']==ACCOUNT and grant['policy_version']==POLICY,'INTENT_TAMPER')
            check(utc(grant['issued_at'])<=utc(now)<utc(grant['expires_at']),'EXPIRED')
            projected=self.risk(c,i,now)
            fill=dict(fill_id='fill:'+id,order_id=id,side=i['side'],quantity=i['quantity'],timestamp=ts(now),simulation=True,source='fixture',**projected)
            c.execute('UPDATE account SET cash=?,pos=? WHERE id=?',(fill['cash'],fill['position'],ACCOUNT))
            c.execute('UPDATE orders SET status=?,fill=? WHERE id=?',('FILLED',canonical(fill),id))
            self._audit_in_tx(c,'paper-executor','ORDER_FILLED','ACCEPTED',{'request_id':id,'fill_id':fill['fill_id']})
            self.event(c,'FILLED',fill,now)
            return fill
    def snapshot(self):
        with self.tx() as c:
            a=self.account(c)
            return dict(mode=MODE,account_id=ACCOUNT,cash=a['cash'],position=a['pos'],halted=bool(a['halted']))
    def events(self):
        with self.tx() as c:return [dict(json.loads(r['body']),hash=r['hash']) for r in c.execute('SELECT * FROM events ORDER BY seq')]
    def reconcile(self,now):
        with self.tx() as c:
            a=self.tick(c,now);cash=Decimal('10000.00');pos=0;prev='GENESIS';ok=True;ids=set()
            try:
                for n,r in enumerate(c.execute('SELECT * FROM events ORDER BY seq'),1):
                    b=json.loads(r['body'])
                    check(b['seq']==n and b['prev']==prev and r['hash']==hash_of(b),'EVENT_CHAIN')
                    prev=r['hash']
                    if b['kind']=='FILLED':
                        f=b['payload'];check(f['order_id'] not in ids,'DUP_FILL');ids.add(f['order_id'])
                        delta=f['quantity'] if f['side']=='BUY' else -f['quantity']
                        cash-=delta*cents(f['price'])+cents(f['fee']);pos+=delta
                        check(cash==cents(f['cash']) and pos==f['position'],'FILL_MISMATCH')
                stored={r['id'] for r in c.execute("SELECT id FROM orders WHERE status='FILLED'")}
                check(ids==stored and cash==cents(a['cash']) and pos==a['pos'],'RECONCILE_MISMATCH')
            except (ValueError,KeyError,TypeError):ok=False
            if not ok:c.execute('UPDATE account SET halted=1 WHERE id=?',(ACCOUNT,))
            self.event(c,'RECONCILED',{'ok':ok},now);return ok
    def halt(self,now):
        with self.tx() as c:
            self.tick(c,now);c.execute('UPDATE account SET halted=1 WHERE id=?',(ACCOUNT,));self.event(c,'HALTED',{},now)
