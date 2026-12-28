BEGIN;
CREATE SCHEMA control;
CREATE TABLE control.resource (
 id uuid PRIMARY KEY,
 kind text NOT NULL CHECK(kind IN ('datasets','scenarios','views','runs')),
 revision integer NOT NULL DEFAULT 1 CHECK(revision>0),
 body jsonb NOT NULL,
 state text NOT NULL DEFAULT 'ready' CHECK(state IN ('ready','queued','running','cancelled','completed','failed')),
 owner uuid,
 deadline timestamptz,
 seq bigint NOT NULL DEFAULT 0,
 snapshot jsonb NOT NULL DEFAULT '{}',
 created timestamptz NOT NULL DEFAULT clock_timestamp(),
 CHECK ((state='running')=(owner IS NOT NULL) AND (owner IS NULL)=(deadline IS NULL)),
 CHECK ((kind='runs')=(state<>'ready'))
);
CREATE INDEX queue_head ON control.resource (state,created);
CREATE TABLE control.event (
 run_id uuid REFERENCES control.resource,
 seq bigint NOT NULL,
 frame jsonb NOT NULL,
 PRIMARY KEY(run_id,seq)
);
CREATE TABLE control.audit (
 serial bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 at timestamptz NOT NULL DEFAULT clock_timestamp(),
 principal text NOT NULL,
 action text NOT NULL,
 resource_id uuid NOT NULL REFERENCES control.resource,
 revision integer NOT NULL,
 command uuid UNIQUE,
 request jsonb,
 response jsonb,
 UNIQUE(resource_id,revision)
);
COMMIT;
