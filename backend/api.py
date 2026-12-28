"""Operator writes and read-only subscriptions for the Eixample experiment."""
import asyncio
import secrets
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, Header, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse
from backend.report import sheet
from backend.pairs import launch
from backend.contracts import Pair, PairRequest
from fastapi.exceptions import RequestValidationError
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from psycopg import Error
from psycopg.types.json import Jsonb

from backend.contracts import Comparison, Dataset, Record, Scenario, Start, View
from backend.store import audit, connect, expire, secret
from traffic.experiment import delta

app = FastAPI(title='URBANX control', version='1.0', docs_url=None, redoc_url=None)
bearer = HTTPBearer()
Kind = Literal['datasets','scenarios','views','runs']
Key = Annotated[UUID, Header(alias='Idempotency-Key')]
Revision = Annotated[int, Header(alias='If-Match', ge=1)]
FIELDS = 'id,kind,revision,state,body'


@app.exception_handler(RequestValidationError)
async def invalid(_, exc):
    return JSONResponse({'detail': 'invalid request'}, status_code=422)


@app.exception_handler(Error)
async def database_error(_, exc):
    return JSONResponse({'detail': 'database unavailable'}, status_code=503)


def role(token):
    op, read = secret('OPERATOR_TOKEN'), secret('VIEWER_TOKEN')
    if min(len(op), len(read)) < 32 or op == read or not token.isascii():
        return None
    if secrets.compare_digest(token, op):
        return 'operator'
    if secrets.compare_digest(token, read):
        return 'viewer'


def reader(auth: HTTPAuthorizationCredentials = Depends(bearer)):
    if not role(auth.credentials):
        raise HTTPException(403)


def operator(auth: HTTPAuthorizationCredentials = Depends(bearer)):
    if role(auth.credentials) != 'operator':
        raise HTTPException(403)


read = [Depends(reader)]
write = [Depends(operator)]


def get(db, kind, rid, lock=False):
    row = db.execute(f"SELECT {FIELDS} FROM control.resource WHERE kind=%s AND id=%s"
                     + (' FOR UPDATE' if lock else ''), (kind, rid)).fetchone()
    if not row:
        raise HTTPException(404)
    return row


def mutate(kind, key, model, rid=None, rev=None):
    body = model.model_dump(mode='json') if model else {}
    request = dict(kind=kind, id=str(rid), revision=rev, body=body)
    with connect() as db:
        # Serialize short operator transactions, never the SUMO computation.
        db.execute("SELECT pg_advisory_xact_lock(21001)")
        prior = db.execute("SELECT request,response FROM control.audit WHERE command=%s", (key,)).fetchone()
        if prior:
            if prior['request'] != request:
                raise HTTPException(409, 'command key reused')
            return prior['response']
        expire(db)
        if rid:
            row = get(db, kind, rid, True)
            if row['revision'] != rev:
                raise HTTPException(409, 'stale revision')
            if kind == 'runs':
                if row['state'] not in ('queued','running'):
                    raise HTTPException(409, 'terminal run')
                db.execute("""UPDATE control.resource SET state='cancelled',owner=NULL,deadline=NULL,
                            revision=revision+1 WHERE id=%s""", (rid,))
                action = 'cancel'
            else:
                db.execute("UPDATE control.resource SET body=%s,revision=revision+1 WHERE id=%s",
                           (Jsonb(body), rid))
                action = 'replace'
        else:
            if kind == 'scenarios':
                get(db, 'datasets', body['dataset'])
            if kind == 'runs':
                scenario = get(db, 'scenarios', body['scenario'])['body']
                dataset = get(db, 'datasets', scenario['dataset'])['body']
                body = dict(body, settings=scenario, network=dataset['network'])
                if db.execute("""SELECT count(*) AS n FROM control.resource
                               WHERE state IN ('queued','running')""").fetchone()['n'] >= 12:
                    raise HTTPException(429, 'queue full')
            rid = uuid4()
            db.execute("INSERT INTO control.resource(id,kind,body,state) VALUES (%s,%s,%s,%s)",
                       (rid, kind, Jsonb(body), 'queued' if kind=='runs' else 'ready'))
            action = 'create'
        response = Record.model_validate(get(db, kind, rid)).model_dump(mode='json')
        audit(db, response, action, key, request, response)
        return response


@app.get('/health')
def health():
    with connect() as db:
        db.execute("SELECT id FROM control.resource LIMIT 0")
    return {'status': 'ready'}


@app.post('/v1/datasets', dependencies=write)
def register(item: Dataset, key: Key) -> Record:
    return mutate('datasets', key, item)


@app.post('/v1/scenarios', dependencies=write)
def scenario(item: Scenario, key: Key) -> Record:
    return mutate('scenarios', key, item)


@app.post('/v1/views', dependencies=write)
def view(item: View, key: Key) -> Record:
    return mutate('views', key, item)


@app.put('/v1/views/{rid}', dependencies=write)
def update(rid: UUID, item: View, key: Key, revision: Revision) -> Record:
    return mutate('views', key, item, rid, revision)


@app.post('/v1/runs', dependencies=write)
def enqueue(item: Start, key: Key) -> Record:
    return mutate('runs', key, item)


@app.post('/v1/runs/{rid}/cancel', dependencies=write)
def cancel(rid: UUID, key: Key, revision: Revision) -> Record:
    return mutate('runs', key, None, rid, revision)


@app.get('/v1/comparisons/{baseline}/{closure}', dependencies=read)
def compare(baseline: UUID, closure: UUID) -> Comparison:
    with connect() as db:
        a, b = [get(db, 'runs', rid) for rid in (baseline, closure)]
        if any(r['state']!='completed' for r in (a, b)):
            raise HTTPException(409, 'incomplete pair')
        x, y = a['body'], b['body']
        if (x['network'] != y['network'] or x['settings']['closed'] or
                dict(x['settings'], closed=True) != y['settings']):
            raise HTTPException(409, 'unmatched scenarios')
        try:
            return Comparison(**delta(x['result'], y['result']))
        except ValueError:
            raise HTTPException(409, 'unmatched inputs') from None


@app.get('/v1/audit/{rid}', dependencies=read)
def history(rid: UUID):
    with connect() as db:
        return db.execute("""SELECT serial,at,principal,action,revision FROM control.audit
                           WHERE resource_id=%s ORDER BY serial DESC LIMIT 100""", (rid,)).fetchall()


@app.get('/v1/reports/{dataset}', dependencies=read, response_class=HTMLResponse)
def report(dataset: UUID):
    with connect() as db:
        get(db, 'datasets', dataset)
        runs = db.execute("""SELECT body FROM control.resource WHERE state='completed'
            AND body->'settings'->>'dataset'=%s ORDER BY created LIMIT 11""",(str(dataset),)).fetchall()
    groups = {}
    for row in runs:
        body = row['body']
        settings = body['settings']
        key = (settings['seed'],settings['weather'])
        arms = groups.setdefault(key,{})
        if settings['closed'] in arms:
            raise HTTPException(409, 'ambiguous pair')
        arms[settings['closed']] = body['result']
    if not groups or any(len(v)!=2 for v in groups.values()):
        raise HTTPException(409, 'incomplete pairs')
    pairs = []
    for key in sorted(groups):
        a,b = groups[key][False],groups[key][True]
        if a['input'] != b['input'] or None in (a['median_time_s'], b['median_time_s']):
            raise HTTPException(409, 'incomparable arms')
        pairs.append((a,b,delta(a,b)))
    return sheet(dataset,pairs)


@app.post('/v1/pairs', dependencies=write)
def create_pair(item: PairRequest, key: Key) -> Pair:
    return launch(item, key)


@app.get('/v1/pairs', dependencies=read)
def pairs():
    with connect() as db:
        expire(db)
        return db.execute("""SELECT p.*, a.state AS base_state,b.state AS closure_state
                           FROM control.pair p JOIN control.resource a ON a.id=p.baseline
                           JOIN control.resource b ON b.id=p.closure ORDER BY p.created DESC LIMIT 50""").fetchall()


@app.get('/v1/pairs/{key}', dependencies=read)
def review_pair(key: UUID):
    with connect() as db:
        expire(db)
        pair = db.execute("SELECT * FROM control.pair WHERE id=%s",(key,)).fetchone()
        if not pair:
            raise HTTPException(404)
        for arm in ('baseline','closure'):
            run = get(db,'runs',pair[arm])
            run['frames'] = [r['frame'] for r in db.execute(
                'SELECT frame FROM control.review_frame WHERE run_id=%s ORDER BY second',(pair[arm],))]
            pair[arm] = run
        return pair


@app.get('/v1/{kind}', dependencies=read)
def listing(kind: Kind, limit: int = Query(50, ge=1, le=100)) -> list[Record]:
    with connect() as db:
        expire(db)
        return db.execute(f"SELECT {FIELDS} FROM control.resource WHERE kind=%s ORDER BY created DESC LIMIT %s",
                          (kind, limit)).fetchall()


@app.get('/v1/{kind}/{rid}', dependencies=read)
def fetch(kind: Kind, rid: UUID) -> Record:
    with connect() as db:
        expire(db)
        return get(db, kind, rid)


def batch(db, rid, after):
    """Bounded replay. Rebase when the client has fallen outside the retained window."""
    with db.transaction():
        expire(db)
    with db.transaction():
        db.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
        row = db.execute("SELECT seq,snapshot,state,revision FROM control.resource WHERE id=%s AND kind='runs'",
                         (rid,)).fetchone()
        if not row:
            return [], None
        seq = row['seq']
        meta = dict(version=1, run=str(rid), state=row['state'], revision=row['revision'])
        if after is None or after > seq or after < max(0, seq-63) or (after==0 and seq>0):
            return [dict(meta, type='snapshot', seq=seq, **row['snapshot'])], row
        if after == seq:
            return [], row
        events = db.execute("""SELECT seq,frame FROM control.event WHERE run_id=%s AND seq>=%s
                            ORDER BY seq LIMIT 9""", (rid, after)).fetchall()
        if len(events)<2 or any(e['seq']!=after+i for i,e in enumerate(events)):
            return [dict(meta, type='snapshot', seq=seq, **row['snapshot'])], row
        out = []
        for prev, curr in zip(events, events[1:]):
            frame = curr['frame'].copy()
            old, new = prev['frame']['actors'], frame.pop('actors')
            out.append(dict(meta, type='delta', seq=curr['seq'], **frame,
                            changed={k:v for k,v in new.items() if old.get(k)!=v},
                            removed=sorted(old.keys()-new.keys())))
        return out, row


@app.websocket('/v1/runs/{rid}/stream')
async def stream(ws: WebSocket, rid: UUID, after: int | None = Query(None, ge=0)):
    header = ws.headers.get('authorization','')
    if not header.startswith('Bearer ') or not role(header[7:]):
        await ws.close(code=1008)
        return
    await ws.accept()
    try:
        db = await asyncio.to_thread(connect)
    except Error:
        await ws.close(code=1013)
        return
    try:
        while True:
            messages, row = await asyncio.to_thread(batch, db, rid, after)
            if row is None:
                await ws.close(code=1008)
                return
            for message in messages:
                await asyncio.wait_for(ws.send_json(message), timeout=3)
                after = message['seq']
            if after == row['seq'] and row['state'] in ('cancelled','completed','failed'):
                await ws.send_json(dict(version=1, type='end', state=row['state'], seq=after))
                await ws.close()
                return
            if not messages or after == row['seq']:
                try:
                    event = await asyncio.wait_for(ws.receive(), timeout=.25)
                    if event['type']=='websocket.disconnect':
                        return
                    await ws.close(code=1008)
                    return
                except TimeoutError:
                    pass
    except (WebSocketDisconnect, TimeoutError, OSError):
        return
    except Error:
        await ws.close(code=1013)
    finally:
        db.close()
