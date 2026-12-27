"""Validate package contents independently of the source directory."""
from pathlib import Path
import argparse
import json
import xml.etree.ElementTree as ET
from shapely.geometry import shape
import fiona
import pyarrow.parquet as pq

from geospatial.city import feature_hash
from geospatial.integrity import digest


def audit(folder):
    manifest = json.loads((folder/"manifest.json").read_bytes())
    if manifest["version"]!="urbanx:city:barcelona:1" or manifest["runtime_approved"] is not False:
        raise ValueError("unexpected package version or approval")
    actual = {p.name:digest(p) for p in folder.iterdir() if p.name!="manifest.json"}
    if actual != manifest["files"]:
        raise ValueError("package contents changed")
    features = {}
    path = folder/"city.gpkg"
    if set(fiona.listlayers(path)) != set(manifest["counts"]):
        raise ValueError("unexpected layers")
    for layer,expected in manifest["counts"].items():
        with fiona.open(path,layer=layer) as ds:
            if ds.crs.to_epsg()!=25831 or len(ds)!=expected:
                raise ValueError(layer)
            for row in ds:
                attrs = row.properties
                key = attrs["source_id"]
                geom = shape(row.geometry)
                if key in features or geom.is_empty or not geom.is_valid:
                    raise ValueError(key)
                flags = json.loads(attrs["flags"])
                if any(flags.get("height",{}).get(k)!=attrs[k] for k in ("ground_m","roof_m","confidence")):
                    raise ValueError("column mismatch")
                if flags["layer"]!=layer:
                    raise ValueError("layer mismatch")
                features[key] = dict(geometry=geom,tags=json.loads(attrs["tags"]),**flags)
    if feature_hash(features)!=manifest["feature_sha256"]:
        raise ValueError("feature checksum mismatch")
    if pq.read_metadata(folder/"ground.parquet").num_rows!=manifest["ground_cells"]:
        raise ValueError("ground cell count mismatch")
    ET.parse(folder/"review.svg")
    return manifest["feature_sha256"]


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder",type=Path)
    print(audit(parser.parse_args().folder))
