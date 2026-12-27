BEGIN;
SET LOCAL search_path = urbanx_v1,public;
INSERT INTO source_manifest VALUES ('test:source','synthetic','urn:test',now(),NULL,'test','test',repeat('a',64),'EPSG:25831');
INSERT INTO building VALUES ('test:b','test:source','synthetic',ST_MakeEnvelope(430680,4582930,430700,4582950,25831),0,12,NULL);
INSERT INTO road_lane VALUES ('test:l','test:source','synthetic','test:e',ST_GeomFromText('LINESTRING(430670 4582920,430670 4582950)',25831),2,ARRAY['walk'],1);
INSERT INTO street_tree VALUES ('test:t','test:source','synthetic',ST_SetSRID(ST_Point(430677,4582931),25831),NULL,3,true);
INSERT INTO traffic_mapping VALUES ('test:s','test:e','forward','test:source','synthetic',0.5);
INSERT INTO observation VALUES ('test:s',now(),NULL,'test:source','unavailable');
INSERT INTO scenario VALUES ('test:r','test:source','synthetic',11,'test:d','test:n','baseline',10,now(),50000);
INSERT INTO actor_sample VALUES ('test:r',2,'test:a','test:source','synthetic',DEFAULT,'walk',0,1,0,90,1);
INSERT INTO signal_sample VALUES ('test:r',2,'test:j',0,'test:source','synthetic',DEFAULT,'red');
INSERT INTO outcome VALUES ('test:r','test:source','synthetic',0,1,NULL,NULL,NULL);
DO $$
BEGIN
 IF (SELECT count(*) FROM pg_indexes WHERE schemaname='urbanx_v1' AND indexdef ILIKE '%using gist%') <> 3
 THEN RAISE EXCEPTION 'expected three spatial indexes'; END IF;
 IF NOT EXISTS(SELECT FROM street_tree,building WHERE ST_DWithin(location,footprint,4))
 THEN RAISE EXCEPTION 'distance query failed'; END IF;
 IF NOT EXISTS(SELECT FROM actor_sample JOIN signal_sample USING (run_id,tick,sim_time_s) WHERE sim_time_s=0.1)
 THEN RAISE EXCEPTION 'time mismatch'; END IF;
 BEGIN
   UPDATE building SET roof_m=-1;
   RAISE EXCEPTION 'roof accepted';
 EXCEPTION WHEN check_violation THEN NULL;
 END;
 BEGIN
   INSERT INTO street_tree SELECT * FROM street_tree;
   RAISE EXCEPTION 'duplicate accepted';
 EXCEPTION WHEN unique_violation THEN NULL;
 END;
END $$;
ROLLBACK;
