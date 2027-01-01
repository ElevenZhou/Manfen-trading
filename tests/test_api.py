import tempfile,secrets,unittest
from pathlib import Path
from fastapi.testclient import TestClient
from manfen.api import create_app
from manfen.demo import intent
from manfen.data import QUOTE_TIME as T
class API(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.tokens={r:secrets.token_hex(32) for r in ('research','paper_user','paper_executor')}
        self.client=TestClient(create_app(Path(self.temp.name),self.tokens));self.addCleanup(self.client.close)
    def h(self,r):return {'Authorization':'Bearer '+self.tokens[r]}
    def test_auth(self):
        self.assertEqual(self.client.get('/v1/portfolio').status_code,401)
        self.assertEqual(self.client.get('/v1/portfolio',headers=self.h('paper_executor')).status_code,403)
    def test_research(self):
        h=self.h('research')
        r=self.client.post('/v1/research/runs',headers=h,json={'run_id':'api-demo','as_of':T})
        self.assertEqual(r.status_code,200);self.assertEqual(r.json()['status'],'OK')
        self.assertEqual(self.client.get('/v1/reports/api-demo',headers=h).json()['artifact_hash'],r.json()['artifact_hash'])
    def test_separation(self):
        p={'intent':intent(),'as_of':T}
        self.assertEqual(self.client.post('/v1/paper/intents',headers=self.h('research'),json=p).status_code,403)
        self.assertEqual(self.client.post('/v1/paper/intents',headers=self.h('paper_user'),json=p).status_code,200)
        path='/v1/paper/intents/demo-order'
        self.assertEqual(self.client.post(path+'/approve',headers=self.h('paper_executor'),json={'as_of':T,'confirmed':True}).status_code,403)
        grant=self.client.post(path+'/approve',headers=self.h('paper_user'),json={'as_of':T,'confirmed':True}).json()
        data={'as_of':T,'grant':grant}
        self.assertEqual(self.client.post(path+'/execute',headers=self.h('paper_user'),json=data).status_code,403)
        f=self.client.post(path+'/execute',headers=self.h('paper_executor'),json=data)
        self.assertEqual(f.status_code,200);self.assertEqual(f.json()['position'],10)
    def test_schema(self):
        self.assertEqual(self.client.post('/v1/research/runs',headers=self.h('research'),json={'run_id':'x','as_of':T,'live':True}).status_code,422)
