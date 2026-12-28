BEGIN;
CREATE TABLE control.pair (
 id uuid PRIMARY KEY,
 baseline uuid UNIQUE NOT NULL REFERENCES control.resource,
 closure uuid UNIQUE NOT NULL REFERENCES control.resource,
 settings jsonb NOT NULL,
 created timestamptz NOT NULL DEFAULT clock_timestamp(),
 CHECK (baseline<>closure)
);
CREATE TABLE control.review_frame (
 run_id uuid REFERENCES control.resource,
 second integer CHECK(second BETWEEN 1 AND 240),
 frame jsonb NOT NULL,
 PRIMARY KEY (run_id,second)
);
COMMIT;
