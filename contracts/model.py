"""v1 record definitions, validation and cross-record invariants."""
import json
from datetime import date, datetime
from pathlib import Path

from jsonschema import Draft202012Validator
from shapely.geometry import shape
from simulation.frame import FRAME, instant

ROOT = Path(__file__).parent / "v1"
ID = dict(type="string", pattern=r"^[a-z][a-z0-9_-]*(:[A-Za-z0-9._-]+)+$")
TEXT = dict(type="string", minLength=1)
UTC = dict(type="string", pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,6})?Z$")
NUM = dict(type="number")
POS = dict(type="number", exclusiveMinimum=0)
NONNEG = dict(type="number", minimum=0)
COUNT = dict(type="integer", minimum=0, maximum=2**63-1)
UNIT = dict(length="m", speed="m/s", angle="deg", time="s", step="us")
COMMON = dict(schema_version={"const":"1.0"}, units={"const":UNIT}, source_id=ID,
              provenance={"enum":["measured","inferred","authored","synthetic","unavailable"]})
SAMPLE = dict(run_id=ID, tick=COUNT, sim_time_s=NONNEG)
GEOMETRY = {"building":"footprint", "road_lane":"centreline", "street_tree":"location"}


def nullable(spec):
    return {"anyOf":[spec, {"type":"null"}]}


def array(spec, minimum, maximum=None):
    result = dict(type="array", items=spec, minItems=minimum)
    if maximum:
        result["maxItems"] = maximum
    return result


def geometry(kind):
    point = array(NUM, 2, 2)
    coords = {"Polygon":array(array(point,4),1), "LineString":array(point,2), "Point":point}
    return dict(type="object", properties={"type":{"const":kind},"coordinates":coords[kind]},
                required=["type","coordinates"], additionalProperties=False)


FIELDS = {
    "source_manifest":dict(url=TEXT, fetched_utc=UTC, survey_date=nullable(TEXT), licence=TEXT,
                           attribution=TEXT, checksum=dict(type="string",pattern="^[a-f0-9]{64}$"), crs=TEXT),
    "building":dict(building_id=ID, footprint=geometry("Polygon"), base_m=NUM, roof_m=NUM,
                    facade_type=nullable(TEXT)),
    "road_lane":dict(lane_id=ID, edge_id=ID, centreline=geometry("LineString"), width_m=POS,
                     allowed_modes={**array(TEXT,1),"uniqueItems":True}, speed_mps=POS),
    "traffic_mapping":dict(segment_id=ID, edge_id=ID, direction={"enum":["forward","reverse"]},
                           confidence={**NONNEG,"maximum":1}),
    "street_tree":dict(tree_id=ID, location=geometry("Point"), species=nullable(TEXT),
                       canopy_m=nullable(POS), canopy_estimated=dict(type="boolean")),
    "observation":dict(segment_id=ID, timestamp_utc=UTC, state=nullable(TEXT)),
    "scenario":dict(run_id=ID, seed=COUNT, demand_version=ID, network_version=ID, change=TEXT,
                    duration_s=POS, start_utc=UTC, step_us={"const":FRAME["step_us"]}),
    "actor_sample":dict(**SAMPLE, actor_id=ID, x_m=NUM, y_m=NUM, z_m=NUM,
                        heading_deg={**NONNEG,"exclusiveMaximum":360}, speed_mps=NONNEG, **{"class":TEXT}),
    "signal_sample":dict(**SAMPLE, junction_id=ID, link_index=COUNT, state=TEXT),
    "outcome":dict(run_id=ID, completed=COUNT, unfinished=COUNT, median_trip_s=nullable(NONNEG),
                   p95_queue_m=nullable(NONNEG), mean_wait_s=nullable(NONNEG))
}
KEYS = dict(source_manifest="source_id", building="building_id", road_lane="lane_id",
            traffic_mapping="segment_id edge_id direction", street_tree="tree_id",
            observation="segment_id timestamp_utc", scenario="run_id", actor_sample="run_id tick actor_id",
            signal_sample="run_id tick junction_id link_index", outcome="run_id")


def schema(name):
    fields = {**COMMON, **FIELDS[name]}
    return {"$schema":"https://json-schema.org/draft/2020-12/schema",
            "$id":f"urn:urbanx:v1:{name}", "type":"object", "properties":fields,
            "required":list(fields), "additionalProperties":False,
            "x-primary-key":KEYS[name].split(), "x-transform":FRAME["transform_version"]}


def validate(batch):
    if batch.keys() != FIELDS.keys():
        raise ValueError("require all ten collections")
    sources, edges, runs, segments = set(), set(), {}, set()
    for name in FIELDS:
        validator = Draft202012Validator(schema(name))
        seen = set()
        if not isinstance(batch[name], list):
            raise ValueError(name)
        for row in batch[name]:
            json.dumps(row, allow_nan=False)
            error = next(validator.iter_errors(row), None)
            if error:
                raise ValueError(f"{name}: {error.message}")
            key = tuple(row[k] for k in KEYS[name].split())
            if key in seen:
                raise ValueError(f"duplicate {name} {key}")
            seen.add(key)
            for k, v in row.items():
                if k.endswith("_utc"):
                    datetime.fromisoformat(v)
                if k in ("tick","step_us","seed","completed","unfinished","link_index") and type(v) is not int:
                    raise ValueError("integer required")
            if name == "source_manifest":
                sources.add(row["source_id"])
                if row["survey_date"] is not None:
                    date.fromisoformat(row["survey_date"])
            if row["source_id"] not in sources:
                raise ValueError("unknown source")
            if name in GEOMETRY:
                geom = row[GEOMETRY[name]]
                if name == "building" and any(r[0] != r[-1] for r in geom["coordinates"]):
                    raise ValueError("unclosed polygon")
                obj = shape(geom)
                if obj.is_empty or not obj.is_valid:
                    raise ValueError("invalid geometry")
            if name == "building" and row["roof_m"] <= row["base_m"]:
                raise ValueError("roof must exceed base")
            if name == "street_tree" and row["canopy_estimated"] and row["canopy_m"] is None:
                raise ValueError("missing estimate")
            if name == "road_lane":
                edges.add(row["edge_id"])
            if name == "traffic_mapping":
                if row["edge_id"] not in edges:
                    raise ValueError("unknown edge")
                segments.add(row["segment_id"])
            if name == "observation" and row["segment_id"] not in segments:
                raise ValueError("unknown segment")
            if name == "scenario":
                runs[row["run_id"]] = row
            if "run_id" in row and row["run_id"] not in runs:
                raise ValueError("unknown run")
            if "tick" in row:
                run = runs[row["run_id"]]
                t = row["tick"]*run["step_us"]/1_000_000
                if t != row["sim_time_s"] or t > run["duration_s"]:
                    raise ValueError("clock mismatch")
                instant(run["start_utc"], row["tick"], run["step_us"])
            if name == "outcome" and not row["completed"] and row["median_trip_s"] is not None:
                raise ValueError("no completed trips")


def samples():
    return json.loads((ROOT / "samples.json").read_text(encoding="utf8"))


if __name__ == "__main__":
    validate(samples())
    for name in FIELDS:
        Draft202012Validator.check_schema(schema(name))
        (ROOT / f"{name}.schema.json").write_text(json.dumps(schema(name),indent=2)+"\n",encoding="utf8")
