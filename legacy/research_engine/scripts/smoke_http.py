"""Real localhost HTTP smoke test. Never contacts the Internet."""
import hashlib,json,os,secrets,socket,subprocess,sys,tempfile,time
from pathlib import Path
import httpx

root=Path(__file__).resolve().parents[1]
def main():
    with tempfile.TemporaryDirectory() as tmp:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
        secret=secrets.token_urlsafe(32)
        env=os.environ.copy()
        env["RESEARCH_AUTH_JSON"]=json.dumps([{"token_sha256":hashlib.sha256(secret.encode()).hexdigest(),"tenant":"smoke","subject":"operator","scopes":["research:read","research:run"]}])
        env["RESEARCH_DB"]=str(Path(tmp)/"smoke.db")
        env["RESEARCH_ALLOWED_ORIGINS"]=f"http://127.0.0.1:{port}"
        child=subprocess.Popen([sys.executable,"-m","uvicorn","engine.api:create_app","--factory","--host","127.0.0.1","--port",str(port),"--no-access-log"],cwd=root,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            with httpx.Client(base_url=f"http://127.0.0.1:{port}",timeout=5,trust_env=False) as client:
                for _ in range(100):
                    try:
                        if client.get("/health").status_code==200: break
                    except httpx.TransportError: time.sleep(.05)
                else: raise RuntimeError("server did not start")
                assert client.get("/v1/reports").status_code==401
                assert client.get("/").status_code==200
                headers={"Authorization":"Bearer "+secret}
                report=client.post("/v1/reports",headers=headers,json={"symbol":"DEMO","as_of":"2026-12-27","language":"zh"})
                assert report.status_code==201,report.text
                rid=report.json()["id"]
                assert client.get(f"/v1/reports/{rid}/verify",headers=headers).json()["valid"]
                assert "SIMULATION ONLY" in client.get(f"/v1/reports/{rid}/markdown",headers=headers).text
                assert client.get("/api/settings",headers=headers).status_code==404
                print("localhost HTTP smoke: PASS (public shell, auth 401, create 201, verify, Markdown, settings absent)")
        finally:
            child.terminate()
            try: child.wait(timeout=10)
            except subprocess.TimeoutExpired: child.kill();child.wait()
if __name__=="__main__":main()
