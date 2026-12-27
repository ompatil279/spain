"""Offline, provisional Eixample mesh compiler. Local ENU metres, indexed CCW faces."""
import argparse
from collections import defaultdict
from functools import lru_cache
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

import fiona
import numpy as np
import pyarrow.parquet as pq
import shapely as s
from shapely.affinity import translate
from shapely.geometry import shape

from geospatial.audit import audit
from geospatial.integrity import digest
from simulation.convert import PIN
from simulation.frame import FRAME, local

GROUND = 'f7039140c4bff9d9fbffb55455cbced65dc24802840607beb20ae565565c8014'
AREA = s.box(-192, -192, 192, 192)
WIDTH = {'primary': 14, 'secondary': 10, 'tertiary': 8, 'residential': 6,
         'service': 3, 'living_street': 10, 'pedestrian': 10, 'cycleway': 2.4, 'footway': 2.4}


def polygons(geom):
    if isinstance(geom, s.Polygon):
        if geom.area > 0:
            yield geom
    elif hasattr(geom, 'geoms'):
        for part in geom.geoms:
            yield from polygons(part)


def layers(folder, layer):
    e, n = FRAME['origin_en_m']
    with fiona.open(folder/'city.gpkg', layer=layer) as src:
        for f in sorted(src.filter(bbox=translate(AREA, e, n).bounds), key=lambda f: f.properties['source_id']):
            tags = json.loads(f.properties['tags'])
            if tags.get('indoor') == 'yes' or tags.get('layer', '0') != '0' or tags.get('tunnel') == 'yes':
                continue
            geom = translate(shape(f.geometry), -e, -n)
            if geom.intersects(AREA):
                yield geom, tags, f.properties


def surfaces(links):
    """Partition once before cutting tiles. Higher priority classes own overlaps."""
    groups = defaultdict(list)
    ledger = []
    for line, tags, props in links:
        kind = tags.get('highway')
        if kind not in WIDTH or tags.get('bridge') == 'yes':
            continue
        key = 'road'
        if tags.get('footway') == 'crossing' or tags.get('cycleway') == 'crossing':
            key = 'crossing'
        elif kind == 'cycleway':
            key = 'cycle'
        elif kind in ('living_street', 'pedestrian') or (kind == 'footway' and tags.get('footway') != 'sidewalk' and tags.get('name') in ('Carrer de Girona','Carrer del Consell de Cent')):
            key = 'shared'
        elif kind == 'footway':
            key = 'pavement'
        raw = tags.get('width', '')
        measured = raw.replace('.', '', 1).isdigit() and 0.5 <= float(raw) <= 35
        width = float(raw) if measured else (10 if key == 'shared' else WIDTH[kind])
        groups[key].append(line.buffer(width/2, quad_segs=4, join_style='bevel'))
        ledger.append([props['source_id'], key, width, 'tag' if measured else 'inferred'])
    masks = {k: s.union_all(groups[k], grid_size=.001) for k in
             ['crossing', 'shared', 'cycle', 'road', 'pavement']}
    masks['ramp'] = masks['crossing'].buffer(2, quad_segs=4)
    outer = masks['road'].buffer(2.5, join_style='bevel')
    masks['curb'] = masks['road'].buffer(.25).difference(masks['road'])
    masks['pavement'] = masks['pavement'].union(outer)
    free = AREA
    result = {}
    for key in ['crossing', 'shared', 'cycle', 'road', 'ramp', 'curb', 'pavement']:
        result[key] = free.intersection(masks[key])
        free = free.difference(masks[key])
    result['ground'] = free
    return result, ledger


class Ground:
    """Robust 4 m grid from classified points. Unsupported spans remain flagged."""
    def __init__(self, table):
        e, n = FRAME['origin_en_m']
        xy = np.column_stack([table['east_m'].to_numpy()-e, table['north_m'].to_numpy()-n])
        z = table['ground_m'].to_numpy()
        tree = s.STRtree(s.points(xy))
        self.grid = np.zeros((97, 97))
        self.gaps = []
        for i, j in np.ndindex(self.grid.shape):
            pos = np.array([i*4-192, j*4-192])
            pt = s.Point(pos)
            ids = tree.query(pt, predicate='dwithin', distance=8)
            if len(ids) < 3:
                self.gaps.append(pos.tolist())
                ids = tree.query(pt, predicate='dwithin', distance=40)
            if not len(ids):
                raise ValueError(f'no ground support at {pos}')
            heights = z[ids]
            keep = abs(heights-np.median(heights)) <= 1
            w = 1/(4+np.sum((xy[ids]-pos)**2, axis=1))
            self.grid[i, j] = np.average(heights[keep], weights=w[keep]) if keep.any() else np.median(heights)
        for _ in range(3):
            a = np.pad(self.grid, 1, mode='edge')
            self.grid = (4*self.grid+a[2:, 1:-1]+a[:-2, 1:-1]+a[1:-1, 2:]+a[1:-1, :-2])/8
        self.origin = float(self.grid[48, 48])
        self.grid -= self.origin

    def __call__(self, x, y):
        u, v = (x+192)/4, (y+192)/4
        i, j = min(95, math.floor(u)), min(95, math.floor(v))
        a, b = u-i, v-j
        z = self.grid
        return float((1-a)*((1-b)*z[i, j]+b*z[i, j+1])+a*((1-b)*z[i+1, j]+b*z[i+1, j+1]))


class Mesh:
    def __init__(self):
        self.ids = {}
        self.faces = defaultdict(list)

    def face(self, key, *points):
        ids = []
        for p in points:
            p = tuple(round(float(t), 5) for t in p)
            ids.append(self.ids.setdefault(p, len(self.ids)))
        if len(set(ids)) == 3:
            self.faces[key].extend(ids)

    def cap(self, key, geom, height):
        for part in polygons(geom):
            for tri in s.constrained_delaunay_triangles(part).geoms:
                ring = tri.exterior
                pts = list(ring.coords)[:3]
                if not ring.is_ccw:
                    pts.reverse()
                self.face(key, *((x, y, height(x, y)) for x, y in pts))

    def shell(self, geom, bounds, roof, ground):
        # Clip the original wall lines separately. Never build a wall on a tile cut.
        self.cap('roof', geom.intersection(bounds), lambda x, y: roof)
        for poly in polygons(s.orient_polygons(geom)):
            for ring in (poly.exterior, *poly.interiors):
                for line in s.get_parts(ring.intersection(bounds)):
                    if line.geom_type != 'LineString':
                        continue
                    path = list(line.segmentize(2).coords)
                    for a, b in zip(path, path[1:]):
                        low = (*a, ground(*a)-.3)
                        end = (*b, ground(*b)-.3)
                        self.face('wall', low, end, (*b, roof))
                        self.face('wall', low, (*b, roof), (*a, roof))

    def data(self):
        return dict(vertices=list(self.ids), faces=self.faces)


def shells(folder, origin):
    used = s.Polygon()
    for geom, tags, props in layers(folder, 'buildings'):
        if 'building' not in tags or tags.get('building') in ('no', 'roof'):
            continue
        if props['roof_m'] is None:
            continue
        portion = geom.difference(used)
        if portion.area > .01:
            yield portion, props['roof_m']-origin, props['source_id'], props['confidence']
            used = used.union(geom)


def save(path, obj):
    path.write_text(json.dumps(obj, separators=(',', ':'), allow_nan=False), encoding='utf8')


def compile_scene(folder, target):
    if target.exists():
        raise FileExistsError(target)
    if audit(folder) != PIN or digest(folder/'ground.parquet') != GROUND:
        raise ValueError('unexpected export')
    ground = Ground(pq.read_table(folder/'ground.parquet'))
    roads, ledger = surfaces(layers(folder, 'links'))
    flush = s.union_all([roads[k] for k in ('crossing', 'shared', 'cycle')])

    @lru_cache(None)
    def surface(x, y):
        # Authored 12 cm rise over 25 cm, taper over 2 m at flush approaches.
        point = s.Point(x, y)
        rise = min(1, roads['road'].distance(point)/.25, flush.distance(point)/2)
        return ground(x, y) + .12*rise

    # Node all intersections together so neighbouring triangles share exact 3D edges.
    grid = [s.LineString([(u, -192), (u, 192)]) for u in range(-192, 193, 4)]
    grid += [s.LineString([(-192, u), (192, u)]) for u in range(-192, 193, 4)]
    for mask in roads.values():
        s.prepare(mask)
        grid.extend(p.boundary for p in polygons(mask))
    patches = defaultdict(list)
    for patch in s.polygonize(s.get_parts(s.union_all(grid, grid_size=.001))).geoms:
        p = patch.representative_point()
        key = next((k for k, m in roads.items() if m.covers(p)), 'ground')
        patches[(int(p.x//64), int(p.y//64))].append((key, patch))
    lots = list(shells(folder, ground.origin))
    result = dict(version=6, approved=False, origin=ground.origin, gaps=ground.gaps,
                  streets=ledger, lots=[r[2:] for r in lots], tiles={})
    with TemporaryDirectory(dir=target.parent) as tmp:
        out = Path(tmp)/'grey'
        out.mkdir()
        for i in range(-3, 3):
            for j in range(-3, 3):
                mesh = Mesh()
                e, n = 64*i, 64*j
                bounds = s.box(e, n, e+64, n+64)
                for key, patch in patches[i, j]:
                    mesh.cap(key, patch, surface)
                for geom, roof, *_ in lots:
                    if geom.intersects(bounds):
                        mesh.shell(geom, bounds, roof, ground)
                name = f'E{i}_N{j}.json'
                save(out/name, mesh.data())
                result['tiles'][name] = digest(out/name)
        save(out/'index.json', result)
        out.rename(target)
    print(len(lots), 'shells,', len(ground.gaps), 'weak grid points, origin', ground.origin)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    compile_scene(args.source, args.destination)
