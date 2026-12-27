"""ICGC Territorial LiDAR v3.1, orthometric metres EGM08D595."""
import base64
import json
from pathlib import Path
import struct
import subprocess
import tempfile

import numpy as np
from shapely import contains_xy, prepare
from geospatial.integrity import digest

TILES = {"430582":"3c6536a60e4e4798bfde8f07ac5ae4a8592600be3bb0d4370dcfda4f4920f060",
         "430583":"98db1d6272f0a04959794f14fbf4be234b4fe1fe4cfdedcfb9333d9450972591"}
EXTENT = (430274,4582619,430914,4583259)


def crop(path, dest):
    if digest(path) != TILES[path.stem]:
        raise ValueError("unknown tile revision")
    meta = json.loads(subprocess.check_output(["pdal","info","--metadata",str(path)]))["metadata"]
    # TerraScan stores ProjectedCSTypeGeoKey in VLR 34735, without WKT.
    vlr = next(v for k,v in meta.items() if k.startswith("vlr_") and v.get("record_id")==34735)
    keys = list(struct.iter_unpack("<4H",base64.b64decode(vlr["data"])))
    if (3072,0,1,25831) not in keys[1:]:
        raise ValueError("unexpected horizontal frame")
    xmin,ymin,xmax,ymax = EXTENT
    with tempfile.TemporaryDirectory() as tmp:
        csv = Path(tmp)/"points.csv"
        stages = [{"type":"readers.las","filename":str(path),"override_srs":"EPSG:25831"},
                  {"type":"filters.crop","bounds":f"([{xmin},{xmax}],[{ymin},{ymax}])"},
                  {"type":"filters.expression","expression":"Classification == 2 || Classification == 8 || (Classification >= 3 && Classification <= 6)"},
                  {"type":"writers.text","filename":str(csv),"order":"X,Y,Z,Classification",
                   "keep_unspecified":False,"write_header":False,"precision":3}]
        subprocess.run(["pdal","pipeline","--stdin","--stream"],input=json.dumps(stages),text=True,check=True)
        points = np.loadtxt(csv,delimiter=",",ndmin=2)
        if points.shape[1] != 4 or not np.isfinite(points).all():
            raise ValueError("bad point data")
        np.savez_compressed(dest, points=np.rint(points*[1000,1000,1000,1]).astype(np.int64),
                            source=TILES[path.stem])
    return len(points)


if __name__ == "__main__":
    import sys
    for tile in TILES:
        p = Path(sys.argv[1])/f"{tile}.laz"
        print(tile,crop(p,p.with_suffix(".npz")),flush=True)


def estimate(ground, roof, vegetation=0):
    """Robust local medians. Insufficient evidence propagates as null."""
    g = np.asarray(ground,dtype=float)
    z = np.asarray(roof,dtype=float)
    if not np.isfinite(g).all() or not np.isfinite(z).all():
        raise ValueError("nonfinite height")
    base = round(float(np.median(g)),3) if len(g)>=5 else None
    if len(z):
        delta = np.abs(z-np.median(z))
        z = z[delta<=max(.5,3*1.4826*np.median(delta))]
    top = round(float(np.median(z)),3) if len(z)>=5 else None
    reason = None
    if base is None or top is None:
        reason = "insufficient classified ground or roof"
    elif top<=base:
        reason,top = "roof at or below ground",None
    confidence = "unavailable" if reason else "low"
    if not reason and len(z)>=25 and len(g)>=20 and vegetation<len(z) and np.std(z)<1:
        confidence = "medium"
    return dict(ground_m=base,roof_m=top,ground_count=len(g),roof_count=len(z),
                roof_rejected=len(roof)-len(z),vegetation_excluded=int(vegetation),
                confidence=confidence,reason=reason)


class Cloud:
    """Ten-metre spatial bins avoid a full point-cloud scan per footprint."""
    def __init__(self,points):
        xy = np.floor(points[:,:2]/10).astype(np.int64)
        keys = xy[:,0]*1000000+xy[:,1]
        order = np.argsort(keys,kind="stable")
        self.points = points[order]
        unique, starts = np.unique(keys[order],return_index=True)
        self.bins = dict(zip(unique,zip(starts,[*starts[1:],len(order)])))

    @classmethod
    def load(cls,folder):
        arrays = []
        for tile,sha in TILES.items():
            with np.load(folder/f"{tile}.npz",allow_pickle=False) as archive:
                if str(archive["source"])!=sha:
                    raise ValueError("tile mismatch")
                arrays.append(archive["points"])
        return cls(np.concatenate(arrays)/[1000,1000,1000,1])

    def sample(self,poly):
        if poly.is_empty:
            return np.empty((0,4))
        xmin,ymin,xmax,ymax = np.floor(np.asarray(poly.bounds)/10).astype(int)
        spans = [self.bins.get(x*1000000+y) for x in range(xmin,xmax+1)
                 for y in range(ymin,ymax+1)]
        chunks = [self.points[slice(*pair)] for pair in spans if pair]
        if not chunks:
            return np.empty((0,4))
        pts = np.concatenate(chunks)
        prepare(poly)
        return pts[contains_xy(poly,pts[:,0],pts[:,1])]

    def building(self,poly):
        inside = self.sample(poly.buffer(-.25))
        apron = self.sample(poly.buffer(6).difference(poly))
        ground = apron[np.isin(apron[:,3],[2,8]),2]
        roof = inside[inside[:,3]==6,2]
        radius = 6
        if len(ground)<5 and len(roof)>=5:
            radius = 18
            apron = self.sample(poly.buffer(radius).difference(poly))
            ground = apron[np.isin(apron[:,3],[2,8]),2]
        stats = estimate(ground,roof,np.isin(inside[:,3],[3,4,5]).sum())
        stats["ground_radius_m"] = radius
        if radius>6 and stats["confidence"]=="medium":
            stats["confidence"]="low"
        return stats

    def terrain(self):
        ground = self.points[np.isin(self.points[:,3],[2,8]),:3]
        cells = np.floor(ground[:,:2]/2).astype(np.int64)
        key = cells[:,0]*10000000+cells[:,1]
        order = np.argsort(key)
        _,start,count = np.unique(key[order],return_index=True,return_counts=True)
        # Mean of classified returns in each populated 2 m cell. Holes stay empty.
        values = np.add.reduceat(ground[order,2],start)/count
        return np.column_stack((cells[order[start]]*2+1,values.round(3),count))
