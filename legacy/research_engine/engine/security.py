"""Fail-closed API credentials for local demo; production uses OIDC/BFF."""
import hashlib
import hmac
import json
import os
import re
from dataclasses import dataclass

SCOPES={"research:read","research:run"}
@dataclass(frozen=True)
class Principal:
    tenant: str
    subject: str
    scopes: frozenset[str]

class Auth:
    def __init__(self,config: list[dict]):
        if not isinstance(config,list) or not 1<=len(config)<=100:
            raise ValueError("configure at least one API principal")
        self.records=[]
        seen=set()
        for row in config:
            if set(row)!={"token_sha256","tenant","subject","scopes"}: raise ValueError("invalid credential fields")
            sha=row["token_sha256"]
            if not isinstance(sha,str) or not re.fullmatch("[a-f0-9]{64}",sha) or sha in seen:
                raise ValueError("invalid/duplicate token digest")
            if any(not isinstance(row[x],str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",row[x]) for x in ("tenant","subject")):
                raise ValueError("invalid identity")
            if not isinstance(row["scopes"],list) or not set(row["scopes"])<=SCOPES or not row["scopes"]:
                raise ValueError("invalid scope")
            seen.add(sha)
            self.records.append((sha,Principal(row["tenant"],row["subject"],frozenset(row["scopes"]))))
    @classmethod
    def from_env(cls):
        raw=os.environ.get("RESEARCH_AUTH_JSON")
        if not raw: raise RuntimeError("RESEARCH_AUTH_JSON required; refusing to start")
        try: return cls(json.loads(raw))
        except (ValueError,TypeError,KeyError) as exc:
            raise RuntimeError("Invalid RESEARCH_AUTH_JSON; refusing to start") from None
    def authenticate(self,header):
        if not header or not re.fullmatch(r"Bearer [A-Za-z0-9_-]{43,128}",header):
            return None
        sha=hashlib.sha256(header[7:].encode()).hexdigest()
        match=None
        for expected,p in self.records:
            if hmac.compare_digest(expected,sha): match=p
        return match
