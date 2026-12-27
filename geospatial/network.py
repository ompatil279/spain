"""Use shared OSM node IDs, never spatial proximity, to connect paths."""
from collections import defaultdict
from heapq import heappop, heappush
from math import hypot


def graph(data, screen, street=None):
    g = defaultdict(dict)
    for key, (tags, refs, _) in data["ways"].items():
        if street:
            if not tags.get("name", "").endswith(street) or tags["highway"] in {"cycleway", "path"}:
                continue
        else:
            if tags["highway"] not in {"pedestrian", "footway", "living_street", "path"}:
                continue
            if tags.get("foot", tags.get("access")) in {"no", "private"} or tags.get("tunnel") == "yes":
                continue
            if any(data["nodes"][n][1].get("barrier") for n in refs):
                continue
        for a, b in zip(refs, refs[1:]):
            length = hypot(*(x-y for x, y in zip(screen(a), screen(b))))
            g[a][b] = g[b][a] = (length, key)
    return g


def shortest(g, a, b):
    queue = [(0, a)]
    cost, parent = {a: 0}, {}
    while queue:
        d, n = heappop(queue)
        if n == b:
            path = [b]
            while path[-1] != a:
                path.append(parent[path[-1]])
            return path[::-1]
        if d > cost[n]:
            continue
        for nxt, (length, _) in g[n].items():
            if d+length < cost.get(nxt, float("inf")):
                parent[nxt], cost[nxt] = n, d+length
                heappush(queue, (d+length, nxt))
    raise ValueError(f"No connection {a} to {b}")


def blocks(data, columns, rows, metres):
    streets = {name: graph(data, metres, name) for name in columns+rows}
    junctions = {}
    for i, col in enumerate(columns):
        for j, row in enumerate(rows):
            choices = streets[col].keys() & streets[row].keys()
            if not choices:
                raise ValueError(f"Missing junction {col} / {row}")
            coords = [data["nodes"][n][0] for n in sorted(choices)]
            junctions[i, j] = [round(sum(axis)/len(coords), 9) for axis in zip(*coords)]
    for j in range(3):
        for i in range(3):
            corners = [(i,j),(i+1,j),(i+1,j+1),(i,j+1),(i,j)]
            yield [junctions[key] for key in corners]


def walk(data, metres):
    g = graph(data, metres)
    pt = lambda n: data["nodes"][n][0]
    def arm(target):
        path = shortest(g, "11142084213", target)
        left, points, ways = 150, [pt(path[0])], []
        for a,b in zip(path,path[1:]):
            length, way = g[a][b]
            ways.append(way)
            if length >= left:
                points.append([round(x+(y-x)*left/length, 9) for x,y in zip(pt(a),pt(b))])
                return points, ways
            points.append(pt(b))
            left -= length
        raise ValueError("Insufficient path length")
    west, w = arm("6900682066")
    north, n = arm("3047640919")
    return west[::-1]+north[1:], w[::-1]+n
