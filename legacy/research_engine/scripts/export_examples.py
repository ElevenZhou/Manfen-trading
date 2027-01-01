import sys,tempfile,json,secrets,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from engine.research import run_report,markdown,verify_artifact
from engine.models import ReportRequest
from engine.security import Auth
from engine.api import create_app
r=run_report(ReportRequest(symbol="DEMO",as_of="2026-12-27",language="zh"))
assert verify_artifact(r)
(root/"examples/sample-report.json").write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
(root/"examples/sample-report.md").write_text(markdown(r),encoding="utf-8")
with tempfile.TemporaryDirectory() as tmp:
    t=secrets.token_urlsafe(32)
    a=Auth([{"token_sha256":hashlib.sha256(t.encode()).hexdigest(),"tenant":"example","subject":"export","scopes":["research:read","research:run"]}])
    app=create_app(a,Path(tmp)/"test.sqlite")
    (root/"docs/openapi.json").write_text(json.dumps(app.openapi(),ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print("Exported JSON, Markdown and OpenAPI.")
