"""Build the pinned Eixample v1 review package, offline and without credentials."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import tempfile

import fiona
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from shapely.geometry import mapping, shape, Point
from shapely.ops import transform
from shapely import normalize, to_wkb

from geospatial.integrity import ROOT, verify, digest
from geospatial.alignment import compare
from geospatial.elevation import Cloud, TILES
from geospatial.osm import read
from geospatial.qa import render
from geospatial.plan import build
from simulation.frame import FRAME, PROJECT

POINT_HASH = {
    "430582":"12fae24783b9f8ad710f445bfbf2335baf6c96a35f6d054e533fcd63f02b62f2",
    "430583":"8061c491cb6643e3f1a6e54a67794dc1ba2b823d707fd2e8d1cdaa20ae543b57"
}


def encode(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(",",":"))


def write(path,obj):
    path.write_bytes((encode(obj)+"\n").encode())


def feature_hash(features):
    h = hashlib.sha256()
    for key in sorted(features):
        row = features[key]
        geom = row["geometry"]
        attrs = {k:v for k,v in row.items() if k!="geometry"}
        # Link traversal order is semantically significant.
        if geom.geom_type in ("Polygon","MultiPolygon"):
            geom = normalize(geom)
        h.update(encode([key,attrs,to_wkb(geom,hex=True,byte_order=1)]).encode()+b"\n")
    return h.hexdigest()


def geopackage(path,features):
    for layer in sorted({row["layer"] for row in features.values()}):
        fields = {"source_id":"str","tags":"str","confidence":"str","ground_m":"float",
                  "roof_m":"float","flags":"str"}
        with fiona.open(path,"w",driver="GPKG",layer=layer,crs=FRAME["crs"],
                        schema={"geometry":"Unknown","properties":fields},SPATIAL_INDEX="YES") as out:
            def records():
                for key,row in sorted(features.items()):
                    if row["layer"]!=layer:
                        continue
                    stats = row.get("height",{})
                    attrs = dict(source_id=key,tags=encode(row["tags"]),
                                 confidence=stats.get("confidence"),ground_m=stats.get("ground_m"),
                                 roof_m=stats.get("roof_m"),
                                 flags=encode({k:v for k,v in row.items() if k not in ("geometry","tags")}))
                    yield {"geometry":mapping(row["geometry"]),"properties":attrs}
            out.writerecords(records())


def run(src,dst):
    verify()
    if dst.exists():
        raise FileExistsError(dst)
    sources = json.loads((ROOT/"inputs/sources.json").read_bytes())
    osm = src/"core.osm"
    if digest(osm)!=sources[4]["checksum"]:
        raise ValueError("OSM snapshot mismatch")
    agreement = compare(src/"pilot.jpg",src/"local2024.jpg")
    for tile,checksum in POINT_HASH.items():
        with np.load(src/"lidar"/f"{tile}.npz",allow_pickle=False) as archive:
            if hashlib.sha256(archive["points"].astype("<i8",copy=False)).hexdigest()!=checksum:
                raise ValueError("modified point cache")
    cloud = Cloud.load(src/"lidar")
    pilot = json.loads(build()["pilot.geojson"])["features"]
    limits = {f["id"]:transform(PROJECT.transform,shape(f["geometry"])) for f in pilot
              if f["geometry"]["type"]=="Polygon"}
    topology,features,bad = read(osm,limits["routing"])
    for key,geom in limits.items():
        features["urbanx:extent:"+key] = dict(layer="bounds",geometry=geom,tags={})
    for key,row in features.items():
        if row["layer"]=="buildings":
            row["height"] = cloud.building(row["geometry"])
    origin = cloud.sample(Point(*FRAME["origin_en_m"]).buffer(3))
    ground = origin[np.isin(origin[:,3],[2,8]),2]
    terrain = cloud.terrain()
    counts = Counter(r["layer"] for r in features.values())
    missing = dict(lanes_unreported=sum(r["layer"]=="links" and r["lane_count"] is None for r in features.values()),
                   heights=Counter(r["height"]["confidence"] for r in features.values() if "height" in r),
                   clipped=sum(bool(r.get("clipped")) for r in features.values()),
                   quarantine=len(bad), turn_relations=sum(r["tags"].get("type")=="restriction"
                   for r in topology.values() if "members" in r),
                   caveats=["no DWG clearance or scale verification, retain OSM outlines",
                            "no lane or storey imputation, no route permissions inferred",
                            "2 m ground cells outside classified returns left empty",
                            "2021–23 LiDAR predates some green-axis changes",
                            "base from 6 m perimeter or flagged 18 m fallback, inner footprint roof median, relative heights unverified",
                            "building parts may overlap parent outlines, never sum them",
                            "controls pending survey, no traffic enabled"])
    dst.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
        package = Path(tmp)/"city"
        package.mkdir()
        geopackage(package/"city.gpkg",features)
        targets = json.loads((ROOT/"inputs/orthophoto.json").read_bytes())["points"]
        (package/"review.svg").write_text(render(features,targets),encoding="utf8",newline="\n")
        pq.write_table(pa.table(dict(east_m=terrain[:,0],north_m=terrain[:,1],
                                     ground_m=terrain[:,2],returns=terrain[:,3].astype("int64"))),
                       package/"ground.parquet",compression="zstd")
        write(package/"topology.json",topology)
        write(package/"quarantine.json",bad)
        write(package/"missing.json",missing)
        write(package/"residuals.json",agreement)
        write(package/"frame.json",dict(FRAME,source_vertical_datum="EGM08D595",
              candidate_ground_m=round(float(np.median(ground)),3) if len(ground)>=5 else None,
              ground_support=len(ground)))
        manifest = dict(version="urbanx:city:barcelona:1",transform=FRAME["transform_version"],
                        purpose="GIS review",runtime_approved=False,counts=counts,
                        ground_cells=len(terrain),points=len(cloud.points),
                        feature_sha256=feature_hash(features),osm_sha256=digest(osm),
                        lidar_sha256=TILES,point_sha256=POINT_HASH,
                        local_sha256=digest(src/"local2024.jpg"),territorial_sha256=digest(src/"pilot.jpg"),
                        attribution=["© OpenStreetMap contributors https://www.openstreetmap.org/copyright ODbL 1.0",
                                     "ICGC Territorial LiDAR v3.1 and local/territorial orthophotos, CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ cropped, classified and aggregated"],
                        files={p.name:digest(p) for p in package.iterdir()})
        write(package/"manifest.json",manifest)
        package.rename(dst)
    return manifest


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("source",type=Path)
    parser.add_argument("destination",type=Path)
    args=parser.parse_args()
    print(encode(run(args.source,args.destination)))
