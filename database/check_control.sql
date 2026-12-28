BEGIN;
INSERT INTO control.resource (id,kind,body) VALUES
('00000000-0000-0000-0000-000000000001','views','{"east_m":2,"north_m":3}');
DO $$
BEGIN
 IF NOT EXISTS (SELECT 1 FROM control.camera WHERE ST_SRID(position)=25831
 AND abs(ST_X(position)-430691.7544080587)<0.00001 AND abs(ST_Y(position)-4582941.882248016)<0.00001)
 THEN RAISE EXCEPTION 'incorrect view frame'; END IF;
END $$;
ROLLBACK;
