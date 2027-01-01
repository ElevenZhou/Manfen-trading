from __future__ import annotations
import os
import time
from collections import defaultdict, deque
from threading import Lock
from fastapi import FastAPI, HTTPException, Request, Depends, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, PlainTextResponse, HTMLResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
from .security import Auth, Principal
from .store import Store
from .models import ReportRequest, PortfolioRequest, StoredReport, ReportSummary, Verification, PortfolioPreview
from .research import run_report, verify_artifact, markdown, SKILLS, ROOT, VERSION
from .data import MockProvider, ingest
from .evidence import digest
import json

def create_app(auth: Auth|None=None, db_path=None, allowed_hosts=None, allowed_origins=None):
    # No silent fallback even in browser/dev mode.
    auth=auth if auth is not None else Auth.from_env()
    store=Store(db_path or os.environ.get("RESEARCH_DB","./var/reports.sqlite3"))
    hosts=allowed_hosts if allowed_hosts is not None else os.environ.get("RESEARCH_ALLOWED_HOSTS","localhost,127.0.0.1").split(",")
    origins=set(allowed_origins if allowed_origins is not None else os.environ.get("RESEARCH_ALLOWED_ORIGINS","http://127.0.0.1:8000,http://localhost:8000").split(","))
    if "*" in hosts or "*" in origins: raise ValueError("Wildcard hosts/origins forbidden")
    app=FastAPI(title="PanXianzhi Research Engine",version=VERSION,docs_url=None,redoc_url=None,openapi_url=None)
    app.add_middleware(TrustedHostMiddleware,allowed_hosts=hosts)
    limiter=defaultdict(deque)
    lock=Lock()

    @app.middleware("http")
    async def boundary(request:Request,call_next):
        # Reject URL credentials anywhere; authenticated API is header-only.
        if any(k.lower() in {"token","access_token","api_key","apikey"} for k in request.query_params.keys()):
            return JSONResponse({"detail":"URL credentials forbidden"},status_code=400,headers={"Cache-Control":"no-store"})
        origin=request.headers.get("origin")
        if origin and origin not in origins:
            return JSONResponse({"detail":"Origin not allowed"},status_code=403,headers={"Cache-Control":"no-store"})
        if request.url.path not in {"/health","/"}:
            if len(request.headers.getlist("authorization"))!=1:
                p=None
            else:
                p=auth.authenticate(request.headers.get("authorization"))
            if not p:
                return JSONResponse({"detail":"Unauthorized"},status_code=401,headers={"WWW-Authenticate":"Bearer","Cache-Control":"no-store"})
            request.state.principal=p
            if request.method=="POST":
                key=(p.tenant,p.subject)
                with lock:
                    now=time.monotonic(); hits=limiter[key]
                    while hits and hits[0]<=now-60: hits.popleft()
                    if len(hits)>=20:
                        return JSONResponse({"detail":"Rate limit"},status_code=429,headers={"Retry-After":"60","Cache-Control":"no-store"})
                    hits.append(now)
                if request.headers.get("content-type","").split(";")[0].strip().lower()!="application/json":
                    return JSONResponse({"detail":"JSON required"},status_code=415)
                # Bounded stream, including requests without Content-Length.
                size=0
                async for chunk in request.stream():
                    size+=len(chunk)
                    if size>16384:
                        return JSONResponse({"detail":"Body too large"},status_code=413)
                    # request.stream() is consuming; accumulate only up to bounded limit.
                    if not hasattr(request.state,"payload"): request.state.payload=bytearray()
                    request.state.payload.extend(chunk)
                # Starlette Request.body / stream uses cached _body when present.
                request._body=bytes(getattr(request.state,"payload",b""))
        response=await call_next(request)
        response.headers["Cache-Control"]="no-store"
        response.headers["X-Content-Type-Options"]="nosniff"
        response.headers["Referrer-Policy"]="no-referrer"
        response.headers["X-Frame-Options"]="DENY"
        return response

    def reader(request:Request):
        p=request.state.principal
        if "research:read" not in p.scopes: raise HTTPException(403,"research:read required")
        return p
    def runner(request:Request):
        p=request.state.principal
        if not {"research:read","research:run"}<=p.scopes: raise HTTPException(403,"research:read and research:run required")
        return p

    @app.exception_handler(RequestValidationError)
    async def validation_error(request:Request,exc:RequestValidationError):
        # Do not echo arbitrary rejected input (may contain a credential).
        # Avoid user-controlled unknown field names in loc.
        return JSONResponse({"detail":"Invalid request schema","errors":[{"type":e.get("type","invalid")} for e in exc.errors()]},status_code=422)
    @app.get("/health")
    def health():
        return {"status":"ok","mode":"SIMULATION_ONLY"}
    @app.get("/",response_class=HTMLResponse,include_in_schema=False)
    def index():
        return HTMLResponse((ROOT/"examples/browser.html").read_text(encoding="utf-8"),headers={"Content-Security-Policy":"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"})
    @app.get("/v1/skills")
    def skills(p:Principal=Depends(reader)):
        return json.loads(SKILLS.read_text(encoding="utf-8"))
    @app.get("/v1/openapi.json")
    def schema(p:Principal=Depends(reader)):
        return app.openapi()
    @app.post("/v1/reports",status_code=201,response_model=StoredReport)
    def create(body:ReportRequest,p:Principal=Depends(runner)):
        try:
            report=run_report(body)
        except LookupError as e: raise HTTPException(404,str(e)) from None
        except ValueError as e: raise HTTPException(422,str(e)) from None
        if not verify_artifact(report): raise HTTPException(500,"Report verification failed")
        # Same principal + same artifact hash gets same ID (idempotent immutable content).
        return store.add(p,report,report["artifact_hash"])
    @app.get("/v1/reports",response_model=list[ReportSummary])
    def list_reports(limit:int=Query(20,ge=1,le=100),p:Principal=Depends(reader)):
        return store.list(p,limit)
    def get_item(p,rid):
        try: item=store.get(p,rid)
        except LookupError: raise HTTPException(404,"Report not found") from None
        return item
    @app.get("/v1/reports/{report_id}",response_model=StoredReport)
    def get_report(report_id:str,p:Principal=Depends(reader)):
        item=get_item(p,report_id)
        if not verify_artifact(item["report"]): raise HTTPException(409,"Report integrity check failed")
        return item
    @app.get("/v1/reports/{report_id}/markdown",response_class=PlainTextResponse)
    def report_markdown(report_id:str,p:Principal=Depends(reader)):
        item=get_item(p,report_id)
        if not verify_artifact(item["report"]): raise HTTPException(409,"Report integrity check failed")
        return markdown(item["report"])
    @app.get("/v1/reports/{report_id}/verify",response_model=Verification)
    def verify(report_id:str,p:Principal=Depends(reader)):
        item=get_item(p,report_id)
        return {"valid":verify_artifact(item["report"]),"artifact_hash":item["report"]["artifact_hash"]}
    @app.post("/v1/portfolio/preview",response_model=PortfolioPreview)
    def portfolio(body:PortfolioRequest,p:Principal=Depends(runner)):
        # User-supplied mock holdings only; no storage or account connection.
        try:
            snap=MockProvider().snapshot("DEMO",body.as_of)
            e=ingest(snap)
        except ValueError as exc: raise HTTPException(422,str(exc)) from None
        price=e.value("price"); positions=[]
        for h in body.holdings:
            positions.append({"symbol":h.symbol,"quantity":h.quantity,"cost_usd":h.quantity*h.average_cost,
                              "market_value_usd":h.quantity*price,"unrealized_pnl_usd":h.quantity*(price-h.average_cost)})
        total=sum(x["market_value_usd"] for x in positions)+body.cash
        return {"mode":"SIMULATION_ONLY","snapshot_id":digest(snap),"price_evidence":e.items["price"],"positions":positions,
                "cash_usd":body.cash,"total_usd":total,"equity_exposure":sum(x["market_value_usd"] for x in positions)/total,
                "execution_allowed":False}
    # Make authentication contract explicit for client generation.
    old=app.openapi
    def secured_openapi():
        schema=old()
        schema.setdefault("components",{}).setdefault("securitySchemes",{})["BearerAuth"]={"type":"http","scheme":"bearer"}
        for path,methods in schema["paths"].items():
            if path!="/health":
                for op in methods.values():
                    if isinstance(op,dict): op["security"]=[{"BearerAuth":[]}]
        return schema
    app.openapi=secured_openapi
    return app
