import copy
import hashlib
import json
import math
import os
import secrets
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from engine.api import create_app
from engine.security import Auth
from engine.compute import dcf
from engine.vendor.finrobot_math import calculate_ev,calculate_wacc
from engine.vendor.finrobot_redaction import _scrub_data
from engine.data import MockProvider,ingest
from engine.evidence import digest
from engine.models import ReportRequest
from engine.research import run_report,verify_artifact,make_report,verify_claims,markdown,SKILLS
from engine.skills import SkillRegistry

REQUEST={"symbol":"DEMO","as_of":"2026-12-27","language":"zh"}

def token_record(tenant,subject,scopes):
    t=secrets.token_urlsafe(32)
    return t,{"token_sha256":hashlib.sha256(t.encode()).hexdigest(),"tenant":tenant,"subject":subject,"scopes":scopes}
def headers(t):
    return {"Authorization":"Bearer "+t}

class MathTests(unittest.TestCase):
    def setUp(self): self.r=run_report(ReportRequest(**REQUEST))
    def test_skill_deny(self):
        reg=SkillRegistry(SKILLS)
        with self.assertRaises(ValueError): reg.authorize('research.report','report',['broker.place_order'])
        with self.assertRaises(ValueError): reg.authorize('research.valuation_dcf','bull',['compute.dcf'])
    def test_redaction(self):
        text="Authorization: Bearer "+secrets.token_urlsafe(32)
        self.assertIn("[REDACTED]",_scrub_data({"note":text})["note"])
    def test_wacc_known(self):
        ce,w=calculate_wacc(.04,1.15,.05,.055,.21,.15)
        self.assertAlmostEqual(ce,.0975)
        self.assertAlmostEqual(w,.0893925)
    def test_ev_bridge(self):
        self.assertEqual(calculate_ev(8000,1200,700,30,20),8550)
    def test_dcf_hand_calculated_one_year(self):
        actual=dcf(100,0,.1,.02,10,10,1)
        expected=(100/1.1+100*1.02/(.1-.02)/1.1-10)/10
        self.assertAlmostEqual(actual["price"],expected)
    def test_wacc_monotonic(self):
        self.assertGreater(dcf(100,.03,.08,.02,0,10)["price"],dcf(100,.03,.1,.02,0,10)["price"])
    def test_dcf_invalid(self):
        for args in [(100,.03,.02,.02,0,10),(100,.03,.03,.02,0,10),(-1,.03,.1,.02,0,10),(100,.03,.1,.02,1e8,10),(100,.03,.1,.02,0,0),(math.inf,.03,.1,.02,0,10)]:
            with self.subTest(args=args),self.assertRaises(ValueError): dcf(*args)
    def test_future_observation_excluded(self):
        e=ingest(MockProvider().snapshot("DEMO",date(2026,12,27)))
        self.assertEqual(e.value("price"),80)
        e2=ingest(MockProvider().snapshot("DEMO",date(2027,1,27)))
        self.assertEqual(e2.value("price"),95)
    def test_insufficient_snapshot(self):
        with self.assertRaises(ValueError): ingest(MockProvider().snapshot("DEMO",date(2026,1,1)))
    def test_mixed_currency(self):
        snap=copy.deepcopy(self.r["snapshot"]);snap["rows"][2]["unit"]="EUR million"
        with self.assertRaises(ValueError): make_report(snap)
    def test_bad_period(self):
        snap=copy.deepcopy(self.r["snapshot"]);next(x for x in snap["rows"] if x["key"]=="ebitda")["period"]="FY2025"
        with self.assertRaises(ValueError): make_report(snap)
    def test_missing_ev_component(self):
        snap=copy.deepcopy(self.r["snapshot"]);snap["rows"]=[x for x in snap["rows"] if x["key"]!="nci"]
        with self.assertRaises(ValueError): make_report(snap)
    def test_replay_and_sections(self):
        self.assertTrue(verify_artifact(self.r))
        self.assertEqual(self.r,run_report(ReportRequest(**REQUEST)))
        self.assertEqual(len(self.r["sections"]),13)
        self.assertFalse(self.r["committee"]["execution_allowed"])
        self.assertIn("SIMULATION ONLY",markdown(self.r))
    def test_tamper_evidence(self):
        r=copy.deepcopy(self.r);r["evidence"][0]["value"]=999
        self.assertFalse(verify_artifact(r))
    def test_rehash_tampered_artifact_replay(self):
        r=copy.deepcopy(self.r);r["committee"]["execution_allowed"]=True
        r["artifact_hash"]=digest({k:v for k,v in r.items() if k!="artifact_hash"})
        self.assertFalse(verify_artifact(r))
    def test_unknown_claim_and_unbound_number(self):
        items={x["id"]:x for x in self.r["evidence"]}
        for c in [{"role":"bull","text":"Revenue","evidence_ids":["invented"]},{"role":"bull","text":"Revenue 999","evidence_ids":["revenue"]}]:
            with self.assertRaises(ValueError): verify_claims([c],items)
    def test_withhold_disagreement(self):
        snap=copy.deepcopy(self.r["snapshot"])
        for row in snap["rows"]:
            if row["key"].startswith("peer_"): row["value"]=40
        result=make_report(snap)
        self.assertNotIn("valuation_mid",{x["id"] for x in result["evidence"]})
        self.assertTrue(any("midpoint withheld" in x for x in result["warnings"]))
    def test_sensitivity_center(self):
        m={x["id"]:x["value"] for x in self.r["evidence"]}
        self.assertAlmostEqual(m["sensitivity"]["prices"][1][1],m["dcf_base"])
    def test_scenario_weights(self):
        m={x["id"]:x["value"] for x in self.r["evidence"]}
        self.assertAlmostEqual(sum(m[f"prob_{x}"] for x in ("bear","base","bull")),1)
        self.assertTrue(self.r["forecast"]["probabilities_are_assumptions"])

class APITests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.a,ar=token_record("tenant1","user1",["research:read","research:run"])
        self.b,br=token_record("tenant2","user1",["research:read","research:run"])
        self.c,cr=token_record("tenant1","user2",["research:read"])
        self.auth=Auth([ar,br,cr])
        self.client=TestClient(create_app(self.auth,Path(self.tmp.name)/"test.sqlite",["testserver"],["http://testserver"]))
    def tearDown(self):
        self.client.close();self.tmp.cleanup()
    def create(self):
        response=self.client.post("/v1/reports",json=REQUEST,headers=headers(self.a))
        self.assertEqual(response.status_code,201,response.text)
        return response.json()["id"]
    def test_health_no_secrets(self):
        self.assertEqual(self.client.get("/health").json(),{"status":"ok","mode":"SIMULATION_ONLY"})
    def test_auth_missing(self):
        for path in ["/v1/reports","/v1/skills","/v1/openapi.json","/api/settings","/chat"]:
            self.assertEqual(self.client.get(path).status_code,401)
    def test_missing_config(self):
        with patch.dict(os.environ,{},clear=True),self.assertRaises(RuntimeError): create_app()
    def test_invalid_config(self):
        with patch.dict(os.environ,{"RESEARCH_AUTH_JSON":"[]"},clear=True),self.assertRaises(RuntimeError): create_app()
    def test_wrong_token(self):
        self.assertEqual(self.client.get("/v1/reports",headers=headers(secrets.token_urlsafe(32))).status_code,401)
    def test_query_token(self):
        self.assertEqual(self.client.get("/v1/reports",params={"token":self.a}).status_code,400)
    def test_bad_body_does_not_echo_secret(self):
        secret=secrets.token_urlsafe(32)
        r=self.client.post("/v1/reports",headers=headers(self.a),json={**REQUEST,"secret":secret})
        self.assertEqual(r.status_code,422)
        self.assertNotIn(secret,r.text)
    @unittest.skipUnless(os.name=="posix","POSIX file permissions")
    def test_private_db_permission(self):
        self.assertEqual((Path(self.tmp.name)/"test.sqlite").stat().st_mode & 0o777,0o600)
    def test_scope(self):
        self.assertEqual(self.client.post("/v1/reports",headers=headers(self.c),json=REQUEST).status_code,403)
    def test_origin_rejected(self):
        self.assertEqual(self.client.get("/v1/reports",headers={**headers(self.a),"Origin":"https://evil.invalid"}).status_code,403)
    def test_host_rejected(self):
        self.assertEqual(self.client.get("/v1/reports",headers={**headers(self.a),"Host":"evil.invalid"}).status_code,400)
    def test_idempotency_read_verify(self):
        rid=self.create();self.assertEqual(rid,self.create())
        self.assertEqual(len(self.client.get("/v1/reports",headers=headers(self.a)).json()),1)
        self.assertTrue(self.client.get(f"/v1/reports/{rid}/verify",headers=headers(self.a)).json()["valid"])
        self.assertIn("SIMULATION ONLY",self.client.get(f"/v1/reports/{rid}/markdown",headers=headers(self.a)).text)
    def test_isolation(self):
        rid=self.create()
        for t in [self.b,self.c]:
            for suffix in ["","/verify","/markdown"]:
                self.assertEqual(self.client.get(f"/v1/reports/{rid}"+suffix,headers=headers(t)).status_code,404)
            self.assertEqual(self.client.get("/v1/reports",headers=headers(t)).json(),[])
    def test_unsupported_symbol(self):
        self.assertEqual(self.client.post("/v1/reports",json={**REQUEST,"symbol":"AAPL"},headers=headers(self.a)).status_code,404)
    def test_no_orders_or_settings(self):
        for p in ["/api/settings","/v1/orders","/v1/trade","/chat"]:
            self.assertEqual(self.client.get(p,headers=headers(self.a)).status_code,404)
    def test_bad_body_and_large_body(self):
        self.assertEqual(self.client.post("/v1/reports",headers=headers(self.a),json={**REQUEST,"extra":1}).status_code,422)
        self.assertEqual(self.client.post("/v1/reports",headers=headers(self.a),json={"x":"x"*17000}).status_code,413)
    def test_portfolio(self):
        r=self.client.post("/v1/portfolio/preview",headers=headers(self.a),json={"as_of":"2026-12-27","holdings":[{"quantity":10,"average_cost":65}],"cash":200})
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(r.json()["positions"][0]["unrealized_pnl_usd"],150)
        self.assertAlmostEqual(r.json()["equity_exposure"],.8)
        self.assertFalse(r.json()["execution_allowed"])
    def test_openapi_auth(self):
        r=self.client.get("/v1/openapi.json",headers=headers(self.a))
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json()["paths"]["/v1/reports"]["post"]["security"],[{"BearerAuth":[]}])
    def test_rate_limit(self):
        for _ in range(20): self.client.post("/v1/reports",headers=headers(self.a),json={})
        self.assertEqual(self.client.post("/v1/reports",headers=headers(self.a),json={}).status_code,429)

if __name__=="__main__": unittest.main()
