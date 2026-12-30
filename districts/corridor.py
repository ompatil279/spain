"""Build review-only Eixample connector tiles from the audited Step 04 package."""
import argparse
from collections import defaultdict
import heapq
import json
import math
from pathlib import Path
import time

import fiona
from shapely import get_parts, union_all
from shapely.affinity import translate
from shapely.geometry import LineString, box, mapping, shape

from districts.package import Package, trace
from geospatial.audit import audit
from simulation.convert import PIN, SIZE
from simulation.frame import FRAME


def route(city, topology):
    graph = defaultdict(set)
    for way in topology.values():
        tags = way.get("tags", {})
        if (tags.get("highway") != "footway" or tags.get("access") in ("private","no")
                or tags.get("foot") == "no" or tags.get("oneway:foot","no") != "no"):
            continue
        refs = way.get("refs", [])
        for a,b in zip(refs,refs[1:]):
            graph[a].add(b)
            graph[b].add(a)
    positions = {k: city.local(topology[k]["en"]) for k in graph}
    queue = [(0., city.start)]
    distances, previous = {city.start:0.}, {}
    while queue:
        d, node = heapq.heappop(queue)
        if d != distances[node]:
            continue
        if node == city.end:
            path = [node]
            while path[-1] != city.start:
                path.append(previous[path[-1]])
            return [positions[k] for k in reversed(path)]
        for other in sorted(graph[node]):
            new = d + math.dist(positions[node], positions[other])
            if new < distances.get(other, math.inf):
                distances[other], previous[other] = new, node
                heapq.heappush(queue,(new,other))
    raise ValueError("footway gap")


def build(folder, output):
    started = time.perf_counter()
    city = Package.read(Path(__file__).with_name("gracia.json"))
    if (audit(folder) != PIN or city.crs != FRAME["crs"] or city.size != SIZE
            or math.dist(city.origin,FRAME["origin_en_m"]) > 1e-5):
        raise ValueError("pilot revision or frame mismatch")
    topology = json.loads((folder/"topology.json").read_bytes())
    points = route(city,topology)
    owners, metres, _ = trace(city,points)
    back, reverse, _ = trace(city,points[::-1])
    if (owners[0] != (-3,-3) or owners[-1] != city.target or back != owners[::-1]
            or not math.isclose(metres,reverse) or not math.isclose(metres,LineString(points).length)):
        raise ValueError("seam check failed")
    tiles = {(i,j):box(i*SIZE,j*SIZE,(i+1)*SIZE,(j+1)*SIZE) for i,j in owners}
    payload = {cell:{layer:[] for layer in city.layers} for cell in tiles}
    extent = union_all(list(tiles.values())).envelope.buffer(70).envelope
    context = defaultdict(list)
    gap = math.inf
    for layer in city.layers:
        with fiona.open(folder/"city.gpkg",layer=layer) as source:
            for row in source.filter(bbox=translate(extent,*city.origin).bounds):
                geom = translate(shape(row.geometry),-city.origin[0],-city.origin[1])
                key = row.properties["source_id"]
                if key == "osm:way:887356883":
                    gap = geom.distance(box(-192,-192,192,192))
                    if geom.distance(LineString(points).boundary.geoms[-1]) > .01:
                        raise ValueError("missed destination")
                for part in get_parts(geom.intersection(extent)):
                    if part.is_empty:
                        continue
                    context[layer].append(part)
                    for cell,clip in tiles.items():
                        for piece in get_parts(part.intersection(clip)):
                            if piece.is_empty or piece.geom_type != part.geom_type:
                                continue
                            # A point or edge exactly on an upper border belongs to its neighbour.
                            if any(piece.bounds[i] == clip.bounds[i+2] for i in (0,1)):
                                continue
                            payload[cell][layer].append((key,mapping(piece)))
    links = [shape(g) for tile in payload.values() for _,g in tile["links"]]
    if not math.isfinite(gap) or not union_all(links).buffer(.01).covers(LineString(points)):
        raise ValueError("missing clipped footway geometry")
    output.mkdir(parents=True,exist_ok=False)
    for (i,j),tile in payload.items():
        (output/f"{i}_{j}.json").write_text(json.dumps(tile,sort_keys=True))
    stats = dict(runtime=False, source=PIN, metres=metres, gap_m=gap, cells=owners,
                 nodes=len(points), attribution="© OpenStreetMap contributors, ODbL")
    (output/"review.json").write_text(json.dumps(stats,indent=2))
    with (output/"probe.txt").open("w") as f:
        for x,y in points:
            print(x,y,file=f)
    from districts.review import render
    render(output,extent,context,tiles,points,stats)
    print(json.dumps(stats), "elapsed_s", time.perf_counter()-started)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    build(args.folder,args.output)
