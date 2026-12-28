"""Create both jobs or neither. Persist 1 Hz review frames separately from reconnect history."""
from uuid import uuid4
from fastapi import HTTPException
from psycopg.types.json import Jsonb
from backend.store import audit, connect, expire


def launch(request, key):
    settings = request.model_dump(mode='json')
    with connect() as db:
        db.execute('SELECT pg_advisory_xact_lock(21001)')
        pair = db.execute('SELECT id,baseline,closure,settings FROM control.pair WHERE id=%s',(key,)).fetchone()
        if pair:
            if pair['settings'] != settings:
                raise HTTPException(409, 'pair key reused')
            return pair
        if db.execute('SELECT 1 FROM control.audit WHERE command=%s',(key,)).fetchone():
            raise HTTPException(409, 'command key reused')
        data = db.execute("SELECT body FROM control.resource WHERE kind='datasets' AND id=%s",
                          (request.dataset,)).fetchone()
        if not data:
            raise HTTPException(404, 'unknown dataset')
        expire(db)
        if db.execute("SELECT count(*) AS n FROM control.resource WHERE state IN ('running','queued')").fetchone()['n'] > 10:
            raise HTTPException(429, 'need two available job slots')
        arms = []
        for closed in (False, True):
            scenario, run = uuid4(), uuid4()
            arm = dict(settings, closed=closed)
            body = dict(scenario=str(scenario), network=data['body']['network'], settings=arm)
            for rid, kind, payload, state in [(scenario,'scenarios',arm,'ready'),(run,'runs',body,'queued')]:
                db.execute("INSERT INTO control.resource(id,kind,body,state) VALUES (%s,%s,%s,%s)",
                           (rid,kind,Jsonb(payload),state))
                audit(db,dict(id=rid,revision=1),'pair_create',key if not closed and rid==scenario else uuid4(),
                      dict(pair=str(key),settings=arm),dict(id=str(rid)))
            arms.append(run)
        return db.execute("""INSERT INTO control.pair(id,baseline,closure,settings) VALUES (%s,%s,%s,%s)
                           RETURNING id,baseline,closure,settings""", (key,*arms,Jsonb(settings))).fetchone()
