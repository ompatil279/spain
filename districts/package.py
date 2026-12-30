"""Offline district interface. No engine imports or event inputs."""
import json
import math
from dataclasses import dataclass
from pathlib import Path

from pyproj import CRS, Transformer


@dataclass(frozen=True)
class Package:
    name: str
    crs: CRS
    origin: tuple
    layers: tuple
    size: int
    radius: int
    start: str
    end: str
    target: tuple

    @classmethod
    def read(cls, path):
        d = json.loads(Path(path).read_bytes())
        s, route = d["streaming"], d["acceptance"]
        crs = CRS(d["crs"])
        lon, lat = d["origin_lonlat"]
        west, south, east, north = crs.area_of_use.bounds
        if not (crs.is_projected and len(crs.axis_info) == 2
                and all(a.unit_name == "metre" for a in crs.axis_info)
                and west <= lon <= east and south <= lat <= north):
            raise ValueError("invalid metric frame")
        if not (d["version"] == 1 and d["runtime"] is False
                and d["assets"] == {"mode": "geometry-only", "vertical": "unverified"}
                and d["demand"] == {"mode": "disabled"}
                and "links" in d["layers"] and set(d["layers"]) <= {"links","buildings","trees"}
                and s["source"] == "player" and type(s["cell_m"]) is int
                and 0 < s["cell_m"] <= 1024 and type(s["radius"]) is int
                and 1 <= s["radius"] <= 4 and route["return"] is True
                and route["start"] != route["end"] and len(route["target"]) == 2
                and all(type(v) is int for v in route["target"])):
            raise ValueError("invalid review package")
        origin = Transformer.from_crs(4326, crs, always_xy=True).transform(lon, lat, errcheck=True)
        return cls(d["id"], crs, origin, tuple(d["layers"]), s["cell_m"], s["radius"],
                   route["start"], route["end"], tuple(route["target"]))

    def local(self, en):
        return en[0]-self.origin[0], en[1]-self.origin[1]

    def owner(self, point):
        return tuple(math.floor(v/self.size) for v in point)

    def split(self, a, b):
        # Intersect every grid plane, even when a long edge skips whole cells.
        cuts = {0., 1.}
        for x, y in zip(a, b):
            lo, hi = sorted((x, y))
            for k in range(math.floor(lo/self.size)+1, math.ceil(hi/self.size)):
                cuts.add((k*self.size-x)/(y-x))
        def at(t):
            return tuple(x+(y-x)*t for x,y in zip(a,b))
        times = sorted(cuts)
        for i,j in zip(times, times[1:]):
            yield self.owner(at((i+j)/2)), at(i), at(j)


@dataclass(frozen=True)
class Transition:
    district: str
    cell: tuple
    sequence: int

    def nexus(self):
        return ("district.entered", self.district, self.cell, self.sequence)

    def sentinel(self):
        return ("stream.transition", self.district, self.sequence)


def trace(package, points, nexus=None, sentinel=None):
    """Sinks receive immutable values. Their responses have no authority."""
    owners, faults = [], []
    length = 0.
    for a,b in zip(points,points[1:]):
        for cell,p,q in package.split(a,b):
            length += math.dist(p,q)
            if owners and owners[-1] == cell:
                continue
            if owners and max(abs(x-y) for x,y in zip(owners[-1],cell)) > package.radius:
                raise ValueError("destination outside previous streaming window")
            owners.append(cell)
            event = Transition(package.name, cell, len(owners))
            for key, sink, payload in (("NEXUS", nexus, event.nexus),
                                       ("SENTINEL", sentinel, event.sentinel)):
                if sink is not None:
                    try:
                        sink(payload())
                    except Exception:
                        faults.append((key, event.sequence))
    return owners, length, faults
