"""Build into a new directory and read back all ten versioned collections."""
import argparse
import csv
import json
from pathlib import Path
import tempfile

import fiona
from fiona.model import to_dict
import pyarrow as pa
import pyarrow.parquet as pq
from shapely.geometry import shape, mapping
from shapely.ops import transform

from contracts.model import FIELDS, GEOMETRY, KEYS, samples, schema, validate
from geospatial.integrity import digest, verify
from geospatial.plan import build
from simulation.frame import FRAME, PROJECT

CSV = ("traffic_mapping", "outcome")
DENSE = ("observation", "actor_sample", "signal_sample")
GPKG = "fixtures.gpkg"


def write_json(path, obj):
    path.write_bytes((json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False)+"\n").encode())


def geometry_layer(path, name, rows):
    field = GEOMETRY[name]
    kind = FIELDS[name][field]["properties"]["type"]["const"]
    key = KEYS[name]
    layout = {"geometry":kind,"properties":{key:"str", "source_id":"str", "properties_json":"str"}}
    with fiona.open(path, "w", driver="GPKG", crs=FRAME["crs"], layer=name, schema=layout) as layer:
        for row in rows:
            attrs = {k:v for k,v in row.items() if k != field}
            layer.write({"geometry":row[field], "properties":{
                key:row[key], "source_id":row["source_id"], "properties_json":json.dumps(attrs)}})


def survey(path):
    verify()
    document = json.loads(build()["pilot.geojson"])
    # Review boundaries are separate from synthetic geometry and player navigation.
    with fiona.open(path, "w", driver="GPKG", crs=FRAME["crs"], layer="review_bounds",
                    schema={"geometry":"Polygon","properties":{"id":"str","status":"str"}}) as layer:
        for f in document["features"]:
            if f["geometry"]["type"] == "Polygon":
                polygon = transform(PROJECT.transform, shape(f["geometry"]))
                layer.write({"geometry":mapping(polygon),
                             "properties":{"id":"osm:review:"+f["id"],"status":"review only"}})


def dense_table(name, rows):
    fields = schema(name)["properties"]
    types = {"integer":pa.int64(), "number":pa.float64(), "string":pa.string()}
    columns = {}
    for k, spec in fields.items():
        values = [r[k] for r in rows]
        if k == "units":
            columns[k] = pa.array(values, type=pa.struct({key:pa.string() for key in spec["const"]}))
        else:
            kind = spec.get("anyOf",[spec])[0].get("type","string")
            columns[k] = pa.array(values, type=types[kind])
    return pa.table(columns).replace_schema_metadata({b"contract":schema(name)["$id"].encode()})


def export(folder, data):
    validate(data)
    if folder.exists():
        raise FileExistsError(folder)
    folder.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
        dst = Path(tmp)/"offline"
        dst.mkdir()
        write_json(dst/"frame.json", FRAME)
        survey(dst/"survey.gpkg")
        for name, rows in data.items():
            if name in GEOMETRY:
                geometry_layer(dst/GPKG, name, rows)
            elif name in DENSE:
                pq.write_table(dense_table(name,rows), dst/f"{name}.parquet", compression="zstd")
            elif name in CSV:
                with (dst/f"{name}.csv").open("w", encoding="utf8", newline="") as out:
                    keys = list(schema(name)["properties"])
                    writer = csv.writer(out)
                    writer.writerow(keys)
                    writer.writerows([[json.dumps(row[k]) for k in keys] for row in rows])
            else:
                write_json(dst/f"{name}.json",rows)
            write_json(dst/f"{name}.schema.json",schema(name))
        write_json(dst/"manifest.json",dict(version=1, mode="fixture", runtime_approved=False,
                   survey="© OpenStreetMap contributors https://www.openstreetmap.org/copyright ODbL 1.0",
                   sha256={p.name:digest(p) for p in dst.iterdir()}))
        if load(dst) != data:
            raise ValueError("round-trip mismatch")
        dst.rename(folder)


def load(folder):
    manifest = json.loads((folder/"manifest.json").read_bytes())
    files = {p.name:digest(p) for p in folder.iterdir() if p.name != "manifest.json"}
    if manifest["sha256"] != files or manifest["version"] != 1 or manifest["runtime_approved"] is not False:
        raise ValueError("manifest mismatch")
    if json.loads((folder/"frame.json").read_bytes()) != FRAME:
        raise ValueError("unexpected frame")
    data = {}
    for name in FIELDS:
        if json.loads((folder/f"{name}.schema.json").read_bytes()) != schema(name):
            raise ValueError("schema drift")
        if name in GEOMETRY:
            data[name] = []
            with fiona.open(folder/GPKG,layer=name) as layer:
                if layer.crs.to_epsg() != 25831:
                    raise ValueError("unexpected CRS")
                for f in layer:
                    row = json.loads(f.properties["properties_json"])
                    for k in (KEYS[name],"source_id"):
                        if f.properties[k] != row[k]:
                            raise ValueError("feature ID mismatch")
                    row[GEOMETRY[name]] = json.loads(json.dumps(to_dict(f.geometry)))
                    data[name].append(row)
        elif name in DENSE:
            data[name] = pq.read_table(folder/f"{name}.parquet").to_pylist()
        elif name in CSV:
            with (folder/f"{name}.csv").open(encoding="utf8", newline="") as stream:
                data[name] = [{k:json.loads(v) for k,v in r.items()} for r in csv.DictReader(stream)]
        else:
            data[name] = json.loads((folder/f"{name}.json").read_bytes())
    validate(data)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if not args.verify:
        export(args.folder, samples())
    result = load(args.folder)
    print("Verified",len(result),"collections and",sum(map(len,result.values())),"synthetic records")
