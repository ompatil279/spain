"""Compile an audited 04 package into an offline, non-navigational line overlay."""
import argparse
import json
from pathlib import Path
import zlib

import fiona
from shapely import get_parts
from shapely.geometry import box, shape

from geospatial.audit import audit
from simulation.frame import FRAME

PROJECT = Path(__file__).parent / "UrbanX"
OUTPUT = PROJECT / "Content/UrbanXData/Eixample.uxcity"
PIN = "421702fe7cc77389682cdf53c9f1e0d1769343cd44e006b510ea1785d67bc93c"
SIZE = 64
RANGE = range(-3,3)


def segments(geometry, col, row):
    """Split outlines rather than filling courtyards or drawing artificial walls."""
    e,n = FRAME["origin_en_m"]
    x,y = e+col*SIZE,n+row*SIZE
    mask = box(x,y,x+SIZE,y+SIZE)
    if geometry.geom_type.endswith("Polygon"):
        geometry = geometry.boundary
    for part in get_parts(geometry.intersection(mask)):
        if part.geom_type != "LineString":
            continue
        points = [(round((a-e)*100),round((b-n)*100)) for a,b in part.coords]
        for a,b in zip(points,points[1:]):
            if a == b:
                continue
            # Half-open ownership for coincident boundaries.
            if a[0]==b[0]==(col+1)*6400 or a[1]==b[1]==(row+1)*6400:
                continue
            yield (*a,*b)


def compile_city(folder):
    if audit(folder)!=PIN:
        raise ValueError("unreviewed GIS revision")
    source = json.loads((folder/"frame.json").read_bytes())
    if any(source.get(k)!=v for k,v in FRAME.items()):
        raise ValueError("frame changed")
    lines = []
    east,north = FRAME["origin_en_m"]
    for layer,code in [("links","R"),("buildings","B")]:
        with fiona.open(folder/"city.gpkg",layer=layer) as ds:
            for i in RANGE:
                for j in RANGE:
                    x,y = east+i*SIZE,north+j*SIZE
                    for feature in ds.filter(bbox=(x,y,x+SIZE,y+SIZE)):
                        key = feature.properties["source_id"]
                        for coords in segments(shape(feature.geometry),i,j):
                            lines.append(" ".join(map(str,(code,i,j,key,*coords))))
    body = ("\n".join(sorted(lines))+"\n").encode("ascii")
    header = f"UX05 REVIEW {PIN} 11142084213 6400 50000 {len(lines)} {zlib.crc32(body)}\n"
    return header.encode("ascii")+body


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder",type=Path)
    parser.add_argument("--check",action="store_true")
    args = parser.parse_args()
    payload = compile_city(args.folder)
    if args.check:
        if OUTPUT.read_bytes()!=payload:
            raise SystemExit("stale Unreal payload")
    else:
        temp = OUTPUT.with_suffix(".tmp")
        temp.write_bytes(payload)
        temp.replace(OUTPUT)
    print(payload.splitlines()[0].decode())
