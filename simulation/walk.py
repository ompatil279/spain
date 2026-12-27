"""Offline mesh probe, not a recording or certification of street access."""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import shapely as s

from geospatial.integrity import ROOT, digest
from simulation.frame import local
from simulation.greybox import AREA, save

COLORS = dict(road='#475565', pavement='#8296a1', shared='#528e91', cycle='#328a70',
              ramp='#ddb36f', crossing='#fff2bd', ground='#26374a', curb='#b1bbbc',
              roof='#b7c5cf')


def triangles(folder):
    index = json.loads((folder/'index.json').read_bytes())
    for name, expected in index['tiles'].items():
        if digest(folder/name) != expected:
            raise ValueError(name)
        mesh = json.loads((folder/name).read_bytes())
        vertices = np.asarray(mesh['vertices'])
        for key, indices in mesh['faces'].items():
            yield key, vertices[np.asarray(indices).reshape(-1, 3)]


def height(t, pt):
    a, b, c = t
    u, v = np.linalg.solve(np.stack([b[:2]-a[:2], c[:2]-a[:2]], axis=1), pt-a[:2])
    return float(a[2]+u*(b[2]-a[2])+v*(c[2]-a[2]))


def probe(folder, out):
    features = json.loads((ROOT/'pilot.geojson').read_bytes())['features']
    coords = next(f for f in features if f['id'] == 'walk')['geometry']['coordinates']
    route = s.LineString([local(*p, 0)[:2] for p in coords])
    paths, walls, faces, keys = [], [], [], []
    edge = Counter()
    canvas = Image.new('RGB', (1440, 1610), '#101c29')
    draw = ImageDraw.Draw(canvas)

    def xy(p):
        return (720+p[0]*3.75, 720-p[1]*3.75)

    for key, group in sorted(triangles(folder), key=lambda x: x[0] == 'roof'):
        for t in group:
            if key == 'wall':
                walls.append(s.LineString(t[:, :2]))
                continue
            draw.polygon([xy(p) for p in t], COLORS[key])
            if key == 'roof':
                continue
            paths.append(s.Polygon(t[:, :2]))
            faces.append(t)
            keys.append(key)
            for a, b in zip(t, t[[1, 2, 0]]):
                edge[tuple(sorted([tuple(a), tuple(b)]))] += 1
    tree = s.STRtree(paths)
    boundary = s.STRtree(walls)
    area = sum(g.area for g in paths)
    bad_edges = [line for line, count in edge.items() if count != 2 and not
                 any(a == b and abs(a) == 192 for a, b in zip(line[0][:2], line[1][:2]))]
    markers = []

    def sample(p):
        indices = tree.query(p, predicate='intersects')
        if not len(indices):
            raise ValueError(f'no floor at {p}')
        i = int(indices.min())
        gap = p.distance(walls[boundary.nearest(p)])
        return [p.x, p.y, height(faces[i], [p.x, p.y]), keys[i], round(gap, 3)]

    spawn = sample(s.Point(-2.5, -3.5))
    trace = []
    crossings = []
    for d in np.linspace(0, route.length, 1201):
        row = sample(route.interpolate(d))
        if row[-1] < .34:
            markers.append([d, 'wall'])
        if trace:
            prev = trace[-1]
            if abs(row[2]-prev[3]) > .15:
                markers.append([d, 'step'])
            if any(x//64 != y//64 for x, y in zip(row[:2], prev[1:3])):
                crossings.append(round(float(d), 2))
        trace.append([float(d), *row])
    for d, *expected in reversed(trace):
        if sample(route.interpolate(d)) != expected:
            raise ValueError('return mismatch')
    for x in range(240, 1440, 240):
        draw.line((x, 0, x, 1440), '#556578', 2)
        draw.line((0, x, 1440, x), '#556578', 2)
    draw.line([xy(p) for p in route.coords], '#062231', 15)
    draw.line([xy(p) for p in route.coords], '#ffb642', 8)
    for d in crossings:
        draw.circle(xy(route.interpolate(d).coords[0]), 8, '#ffffff')
    for d, _ in markers:
        draw.circle(xy(route.interpolate(d).coords[0]), 9, '#ff3050')
    font = ImageFont.load_default(29)
    for label, p in [('A', route.coords[0]), ('B', route.coords[-1]), ('N +', (165, 173))]:
        x, y = xy(p)
        draw.text((x-48, y-16), label, 'white', font, stroke_width=3, stroke_fill='#142b42')
    draw.text((38, 1460), f'URBANX    /    EIXAMPLE      {route.length:.2f} m     |     {len(crossings)} tile changes     |     {len(markers)} flagged samples', 'white', font)
    draw.text((38, 1510), 'Amber: proposed walk     White: tile change     Red: obstacle or step     Grid: 64 m     North up', '#bccdda', font)
    draw.text((38, 1560), 'Offline review   /   © OpenStreetMap contributors, ODbL   /   Modified ICGC LiDAR v3.1, CC BY 4.0', '#bccdda', font)
    out.mkdir(exist_ok=True)
    canvas.save(out/'walk.png')
    report = dict(distance_m=route.length, area_error_m2=area-AREA.area, unmatched_edges=len(bad_edges),
                  spawn=spawn, changes_m=crossings, markers=markers, samples=len(trace), reverse=True,
                  min_wall_clearance_m=min(row[-1] for row in trace),
                  max_delta_m=max(abs(a[3]-b[3]) for a, b in zip(trace, trace[1:])))
    save(out/'trace.json', trace)
    save(out/'review.json', report)
    print(str(report)[:650])
    if markers or abs(area-AREA.area) > .01 or bad_edges or spawn[-1] < .34:
        print('sample edge failures', bad_edges[:2])
        raise SystemExit(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('scene', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    probe(args.scene, args.output)
