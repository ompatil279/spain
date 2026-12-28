"""Integration tests. Use a disposable, migrated database without a running worker."""
import os
from concurrent.futures import ThreadPoolExecutor
from unittest import TestCase
from uuid import uuid4

from fastapi.testclient import TestClient
from backend.api import app
from backend.store import claim, connect, finish, LostLease, publish


def client(role):
    return TestClient(app, headers={'Authorization':'Bearer '+os.environ[role+'_TOKEN']})


def headers(rev=None):
    h = {'Idempotency-Key':str(uuid4())}
    if rev:
        h['If-Match'] = str(rev)
    return h


class Control(TestCase):
    def setUp(self):
        if os.getenv('CONTROL_TEST')!='disposable':
            self.skipTest('isolated test database required')
        self.op = client('OPERATOR')
        self.reader = client('VIEWER')
        self.view = dict(name='Girona', east_m=0, north_m=3, up_m=2, pitch=-4, yaw=10, fov=75)
        self.dataset = self.create('datasets', dict(name='eixample-16',network='a'*64))
        self.scenario = self.create('scenarios', dict(dataset=self.dataset, seed=279, closed=False))

    def create(self, kind, body):
        response = self.op.post('/v1/'+kind, json=body, headers=headers())
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()['id']

    def run_id(self):
        return self.create('runs', dict(scenario=self.scenario))

    def test_permissions_limits(self):
        self.assertEqual(TestClient(app).get('/v1/views').status_code, 401)
        self.assertEqual(self.reader.post('/v1/views', headers=headers(), json=self.view).status_code, 403)
        self.assertEqual(self.op.post('/v1/views', headers=headers(), json=dict(self.view,fov=500)).status_code,422)
        self.assertEqual(self.op.get('/v1/views?limit=200').status_code,422)
        self.assertEqual(self.op.post('/v1/runs', headers=headers(), json={'scenario':self.scenario,
                                                                          'shell':'xx'}).status_code,422)

    def test_idempotence_and_conflict(self):
        key = headers()
        with ThreadPoolExecutor(2) as pool:
            a,b = list(pool.map(lambda _: self.op.post('/v1/views', headers=key, json=self.view).json(), range(2)))
        self.assertEqual(a,b)
        self.assertEqual(self.op.post('/v1/views', headers=key, json=dict(self.view,yaw=0)).status_code,409)
        path = '/v1/views/'+a['id']
        self.assertEqual(self.op.put(path, headers=headers(1), json=dict(self.view,yaw=2)).status_code,200)
        self.assertEqual(self.op.put(path, headers=headers(1), json=self.view).status_code,409)
        history = self.reader.get('/v1/audit/'+a['id']).json()
        self.assertEqual([h['revision'] for h in history],[2,1])
        self.assertNotIn(os.environ['OPERATOR_TOKEN'], str(history))

    def test_dead_worker(self):
        rid = self.run_id()
        job = claim()
        with connect() as db:
            db.execute("UPDATE control.resource SET deadline=now()-interval '1 second' WHERE id=%s",(rid,))
        with self.reader.websocket_connect('/v1/runs/'+rid+'/stream') as ws:
            self.assertEqual(ws.receive_json()['state'],'failed')
            self.assertEqual(ws.receive_json()['type'],'end')
        self.assertEqual(self.reader.get('/v1/runs/'+rid).json()['state'],'failed')
        with self.assertRaises(LostLease):
            finish(job, {'completed':24})

    def test_bounded_queue(self):
        ids = [self.run_id() for _ in range(12)]
        self.assertEqual(self.op.post('/v1/runs', headers=headers(), json={'scenario':self.scenario}).status_code,429)
        for rid in ids:
            self.assertEqual(self.op.post('/v1/runs/'+rid+'/cancel',headers=headers(1)).status_code,200)

    def test_clients_and_gap(self):
        rid = self.run_id()
        path = '/v1/runs/'+rid
        url = path+'/stream'
        with ThreadPoolExecutor(2) as pool:
            jobs = list(pool.map(lambda _:claim(),range(2)))
        self.assertEqual(jobs.count(None),1)
        job = next(j for j in jobs if j)
        self.assertEqual(str(job['id']),rid)
        def send(i):
            publish(db,job,dict(tick=10*i,actors={'one':i} if i%2 else {'two':i},
                                weather={},signals={},metrics={}))
        with connect() as db:
            send(1)
            with self.reader.websocket_connect(url) as a, self.op.websocket_connect(url) as b:
                self.assertEqual(a.receive_json(),b.receive_json())
                send(2)
                event = a.receive_json()
                self.assertEqual(event['removed'],['one'])
                self.assertEqual(event,b.receive_json())
            send(3)
            with self.reader.websocket_connect(url+'?after=1') as c:
                self.assertEqual([c.receive_json()['seq'] for _ in range(2)],[2,3])
            for i in range(4,70):
                send(i)
            with self.reader.websocket_connect(url+'?after=1') as c:
                event = c.receive_json()
                self.assertEqual((event['type'],event['seq'],event['actors']),('snapshot',69,{'one':69}))
            self.assertEqual(db.execute('SELECT count(*) n FROM control.event WHERE run_id=%s',
                                        (rid,)).fetchone()['n'],64)
            self.assertEqual(self.op.post(path+'/cancel', headers=headers(1)).status_code,409)
            self.assertEqual(self.op.post(path+'/cancel', headers=headers(2)).status_code,200)
            with self.assertRaises(LostLease):
                send(70)
            with self.reader.websocket_connect(url+'?after=69') as c:
                self.assertEqual(c.receive_json()['state'],'cancelled')

    def test_atomic_pair(self):
        settings = dict(dataset=self.dataset,seed=279)
        key = headers()
        url = '/v1/pairs'
        self.assertEqual(self.reader.post(url,json=settings,headers=key).status_code,403)
        first = self.op.post(url,json=settings,headers=key).json()
        self.assertEqual(first,self.op.post(url,json=settings,headers=key).json())
        self.assertEqual(self.op.post(url,json=dict(settings,seed=280),headers=key).status_code,409)
        pair = self.reader.get(url+'/'+first['id']).json()
        for arm in ('baseline','closure'):
            run = pair[arm]
            self.assertEqual(run['body']['settings']['closed'],arm=='closure')
            self.assertEqual(run['frames'],[])
            self.assertEqual(self.op.post('/v1/runs/'+run['id']+'/cancel',headers=headers(1)).status_code,200)
