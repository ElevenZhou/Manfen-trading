"""In-process ASGI BFF reference. No public server, network listener or live connector."""
from fastapi import FastAPI, Request, HTTPException, Depends
from pydantic import BaseModel,ConfigDict,StrictStr,StrictBool
from pathlib import Path
import hmac
from .core import *
from .runtime import AgentRuntime
from .store import ReportStore
from .oms import OMS
class Strict(BaseModel):model_config=ConfigDict(extra='forbid')
class Research(Strict):
    run_id:StrictStr;as_of:StrictStr
class Proposal(Strict):
    intent:dict;as_of:StrictStr
class Approval(Strict):
    as_of:StrictStr;confirmed:StrictBool
class Execution(Strict):
    as_of:StrictStr;grant:dict
def create_app(root:Path, tokens:dict):
    # Inject local generated demonstration secrets, distinct scoped tokens. Never persist.
    check(set(tokens)=={'research','paper_user','paper_executor'} and len(set(tokens.values()))==3 and all(isinstance(x,str) and len(x)>=32 for x in tokens.values()),'TOKEN_CONFIG')
    app=FastAPI(title='Manfen Trading fixture BFF',version='1.2.0',docs_url=None,redoc_url=None,openapi_url=None)
    root.mkdir(parents=True,exist_ok=True);store=ReportStore(root/'reports.db');oms=OMS(root/'paper.db')
    def scope(*allowed):
        async def authorize(request:Request):
            token=request.headers.get('Authorization','')
            if not token.startswith('Bearer '):raise HTTPException(401,'AUTH_REQUIRED')
            value=token[7:]
            role=next((r for r,t in tokens.items() if hmac.compare_digest(value.encode(),t.encode())),None)
            if role is None:raise HTTPException(401,'AUTH_REQUIRED')
            if role not in allowed:raise HTTPException(403,'SCOPE_DENIED')
            return role
        return authorize
    @app.exception_handler(Refused)
    async def refuse(request,exc):
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=422,content={'mode':MODE,'error':str(exc)})
    @app.get('/health')
    def health():return {'mode':MODE,'version':'1.2.0'}
    @app.post('/v1/research/runs',dependencies=[Depends(scope('research'))])
    async def run(request:Research):
        result=await AgentRuntime().run(request.as_of,request.run_id)
        if result['status']=='OK':store.put(result)
        return result
    @app.get('/v1/reports/{id}',dependencies=[Depends(scope('research'))])
    def get_report(id:str):return store.get(id)
    @app.get('/v1/portfolio',dependencies=[Depends(scope('paper_user','research'))])
    def portfolio():return oms.snapshot()
    @app.post('/v1/paper/intents',dependencies=[Depends(scope('paper_user'))])
    def propose(r:Proposal):return oms.propose(r.intent,r.as_of)
    @app.post('/v1/paper/intents/{id}/approve',dependencies=[Depends(scope('paper_user'))])
    def approve(id:str,r:Approval):return oms.approve(id,r.as_of,human_confirmed=r.confirmed)
    @app.post('/v1/paper/intents/{id}/execute',dependencies=[Depends(scope('paper_executor'))])
    def execute(id:str,r:Execution):return oms.execute(id,r.grant,r.as_of)
    return app
