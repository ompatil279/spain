BEGIN;
-- Spatial saved-view search, in the same horizontal frame as 001.
CREATE VIEW control.camera AS
 SELECT id,revision,ST_SetSRID(ST_MakePoint(
    (body->>'east_m')::float8+430689.7544080587,
    (body->>'north_m')::float8+4582938.882248016),25831) AS position
 FROM control.resource WHERE kind='views';
CREATE INDEX view_position ON control.resource USING gist
 (ST_SetSRID(ST_MakePoint((body->>'east_m')::float8+430689.7544080587,
    (body->>'north_m')::float8+4582938.882248016),25831)) WHERE kind='views';
COMMIT;
