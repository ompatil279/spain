BEGIN;
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE SCHEMA urbanx_v1;
SET LOCAL search_path = urbanx_v1, public;
CREATE DOMAIN uid AS text CHECK (VALUE ~ '^[a-z][a-z0-9_-]*(:[A-Za-z0-9._-]+)+$');
CREATE DOMAIN positive AS double precision CHECK (VALUE > 0 AND VALUE < 'Infinity');
CREATE DOMAIN nonnegative AS double precision CHECK (VALUE >= 0 AND VALUE < 'Infinity');
CREATE TYPE provenance_kind AS ENUM ('measured','inferred','authored','synthetic','unavailable');

-- v1 column names encode SI units. Input adapters validate the schema and unit envelope first.
CREATE TABLE source_manifest (
 source_id uid PRIMARY KEY, provenance provenance_kind NOT NULL,
 url text NOT NULL, fetched_utc timestamptz NOT NULL, survey_date date,
 licence text NOT NULL, attribution text NOT NULL, checksum text NOT NULL CHECK (checksum ~ '^[a-f0-9]{64}$'),
 crs text NOT NULL
);
CREATE TABLE building (
 building_id uid PRIMARY KEY, source_id uid NOT NULL REFERENCES source_manifest,
 provenance provenance_kind NOT NULL, footprint geometry(Polygon,25831) NOT NULL,
 base_m float8 NOT NULL, roof_m float8 NOT NULL, facade_type text,
 CHECK (roof_m > base_m AND roof_m < 'Infinity' AND base_m > '-Infinity'),
 CHECK (ST_IsValid(footprint) AND NOT ST_IsEmpty(footprint))
);
CREATE INDEX building_gix ON building USING gist(footprint);
CREATE TABLE road_lane (
 lane_id uid PRIMARY KEY, source_id uid NOT NULL REFERENCES source_manifest,
 provenance provenance_kind NOT NULL, edge_id uid NOT NULL, centreline geometry(LineString,25831) NOT NULL,
 width_m positive NOT NULL, allowed_modes text[] NOT NULL CHECK(cardinality(allowed_modes)>0),
 speed_mps positive NOT NULL, CHECK (ST_IsValid(centreline) AND NOT ST_IsEmpty(centreline))
);
CREATE INDEX lane_gix ON road_lane USING gist(centreline);
CREATE INDEX lane_edge ON road_lane(edge_id);
CREATE TABLE street_tree (
 tree_id uid PRIMARY KEY, source_id uid NOT NULL REFERENCES source_manifest,
 provenance provenance_kind NOT NULL, location geometry(Point,25831) NOT NULL CHECK(NOT ST_IsEmpty(location)),
 species text, canopy_m positive, canopy_estimated boolean NOT NULL,
 CHECK (NOT canopy_estimated OR canopy_m IS NOT NULL)
);
CREATE INDEX tree_gix ON street_tree USING gist(location);
CREATE TABLE traffic_mapping (
 segment_id uid, edge_id uid, direction text CHECK(direction IN ('forward','reverse')),
 source_id uid NOT NULL REFERENCES source_manifest, provenance provenance_kind NOT NULL,
 confidence float8 NOT NULL CHECK(confidence BETWEEN 0 AND 1),
 PRIMARY KEY(segment_id, edge_id, direction)
);
CREATE TABLE observation (
 segment_id uid, timestamp_utc timestamptz, state text,
 source_id uid NOT NULL REFERENCES source_manifest, provenance provenance_kind NOT NULL,
 PRIMARY KEY(segment_id,timestamp_utc)
);
CREATE TABLE scenario (
 run_id uid PRIMARY KEY, source_id uid NOT NULL REFERENCES source_manifest,
 provenance provenance_kind NOT NULL, seed bigint NOT NULL CHECK(seed>=0),
 demand_version uid NOT NULL, network_version uid NOT NULL, change text NOT NULL,
 duration_s positive NOT NULL, start_utc timestamptz NOT NULL, step_us integer NOT NULL CHECK(step_us=50000)
);
CREATE TABLE actor_sample (
 run_id uid REFERENCES scenario, tick bigint CHECK(tick>=0), actor_id uid,
 source_id uid NOT NULL REFERENCES source_manifest, provenance provenance_kind NOT NULL,
 sim_time_s numeric GENERATED ALWAYS AS (tick::numeric * 0.05) STORED,
 class text NOT NULL, x_m float8 NOT NULL, y_m float8 NOT NULL, z_m float8 NOT NULL,
 heading_deg float8 NOT NULL CHECK(heading_deg>=0 AND heading_deg<360), speed_mps nonnegative NOT NULL,
 PRIMARY KEY(run_id,tick,actor_id)
);
CREATE TABLE signal_sample (
 run_id uid REFERENCES scenario, tick bigint CHECK(tick>=0), junction_id uid, link_index bigint CHECK(link_index>=0),
 source_id uid NOT NULL REFERENCES source_manifest, provenance provenance_kind NOT NULL,
 sim_time_s numeric GENERATED ALWAYS AS (tick::numeric * 0.05) STORED, state text NOT NULL,
 PRIMARY KEY(run_id,tick,junction_id,link_index)
);
CREATE TABLE outcome (
 run_id uid PRIMARY KEY REFERENCES scenario, source_id uid NOT NULL REFERENCES source_manifest,
 provenance provenance_kind NOT NULL, completed bigint NOT NULL CHECK(completed>=0),
 unfinished bigint NOT NULL CHECK(unfinished>=0), median_trip_s nonnegative,
 p95_queue_m nonnegative, mean_wait_s nonnegative, CHECK(completed>0 OR median_trip_s IS NULL)
);
COMMIT;
