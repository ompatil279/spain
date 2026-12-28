"""Each write and its receipt share one PostgreSQL transaction."""
import os
from pathlib import Path
from uuid import uuid4

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb


def secret(key):
    path = os.getenv(key+'_FILE')
    return Path(path).read_text().strip() if path else os.environ[key]


def connect():
    if 'DATABASE_URL' in os.environ:
        return psycopg.connect(os.environ['DATABASE_URL'], row_factory=dict_row, connect_timeout=4)
    return psycopg.connect(host='db', user='urbanx', dbname='urbanx', password=secret('DB_PASSWORD'),
                           row_factory=dict_row, connect_timeout=4)


def audit(db, row, action, command=None, request=None, response=None):
    db.execute("""INSERT INTO control.audit(principal,action,resource_id,revision,command,request,response)
                  VALUES (%s,%s,%s,%s,%s,%s,%s)""",
               ('operator' if command else 'worker', action, row['id'], row['revision'], command,
                Jsonb(request) if request else None, Jsonb(response) if response else None))


def expire(db):
    rows = db.execute("""UPDATE control.resource SET state='failed',revision=revision+1,
                        owner=NULL,deadline=NULL WHERE state='running' AND deadline<=clock_timestamp()
                        RETURNING id,revision""").fetchall()
    for row in rows:
        audit(db, row, 'lease_expired')


def claim():
    with connect() as db:
        expire(db)
        job = db.execute("""UPDATE control.resource SET state='running',owner=%s,
            deadline=clock_timestamp()+interval '30 seconds',revision=revision+1
            WHERE id=(SELECT id FROM control.resource WHERE state='queued' ORDER BY created
            FOR UPDATE SKIP LOCKED LIMIT 1) RETURNING id,body,owner,revision""", (uuid4(),)).fetchone()
        if job:
            audit(db, job, 'claimed')
        return job


class LostLease(Exception):
    pass


def publish(db, job, frame):
    with db.transaction():
        row = db.execute("""UPDATE control.resource SET seq=seq+1,snapshot=%s,
            deadline=clock_timestamp()+interval '30 seconds' WHERE id=%s AND owner=%s
            AND deadline>clock_timestamp() AND COALESCE((snapshot->>'tick')::int,-1)<%s
            RETURNING seq""", (Jsonb(frame), job['id'], job['owner'], frame['tick'])).fetchone()
        if not row:
            raise LostLease()
        seq = row['seq']
        if frame["tick"] % 20 == 0:
            db.execute("""INSERT INTO control.review_frame SELECT %s,%s,%s WHERE EXISTS
                       (SELECT 1 FROM control.pair WHERE baseline=%s OR closure=%s)""",
                       (job["id"], frame["tick"]//20, Jsonb(frame), job["id"], job["id"]))
        db.execute("INSERT INTO control.event VALUES (%s,%s,%s)", (job['id'], seq, Jsonb(frame)))
        db.execute("DELETE FROM control.event WHERE run_id=%s AND seq<=%s", (job['id'], seq-64))


def finish(job, result=None):
    state = 'completed' if result else 'failed'
    with connect() as db:
        row = db.execute("""UPDATE control.resource SET state=%s,owner=NULL,deadline=NULL,
            body=body||%s,revision=revision+1 WHERE id=%s AND owner=%s AND deadline>clock_timestamp()
            RETURNING id,revision""", (state, Jsonb({'result': result}), job['id'], job['owner'])).fetchone()
        if not row:
            raise LostLease()
        audit(db, row, state)
