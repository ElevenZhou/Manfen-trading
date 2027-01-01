"""Generate one per-launch credential; print for the local operator only."""
import hashlib
import json
import os
import secrets
import uvicorn
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

if __name__=="__main__":
    token=secrets.token_urlsafe(32)
    os.environ["RESEARCH_AUTH_JSON"]=json.dumps([{"token_sha256":hashlib.sha256(token.encode()).hexdigest(),"tenant":"local","subject":"demo","scopes":["research:read","research:run"]}])
    print("Local demo: http://127.0.0.1:8000",flush=True)
    print("One-launch API token (paste into browser form, do not log/share): "+token,flush=True)
    uvicorn.run("engine.api:create_app",factory=True,host="127.0.0.1",port=8000,access_log=False)
