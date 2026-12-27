"""Review mapped objects against the greybox without implying a municipal survey."""
import argparse
from collections import Counter
import csv
import json
import math
from pathlib import Path

import shapely as s

from art.kit import config
from geospatial.audit import audit
from geospatial.integrity import ROOT
from simulation.convert import PIN
from simulation.frame import ORIGIN, local
from simulation.greybox import AREA, save
from simulation.walk import triangles, height

TILES = Path(__file__).parent/'UrbanX/Content/UrbanXData/Grey'
RADII = {'tree':.25, 'bench':1.05, 'bicycle_parking':1.2, 'waste_basket':.35}


def inventory(path):
    by_id = {}
    with path.open(encoding='utf-8-sig',newline='') as src:
        for row in csv.DictReader(src):
            key = row['id'].strip()
            if not key or key in by_id:
                raise ValueError('missing or duplicate inventory ID')
            p = s.Point(local(float(row['longitude']),float(row['latitude']),0)[:2])
            if AREA.covers(p):
                by_id[key] = (p,row['species'].strip() or None)
    return by_id


def join(trees, records):
    """Only accept unique mutual one-to-one candidates within a metre."""
    choices = {k:[r for r,(q,_) in records.items() if q.distance(p)<=1] for k,p in trees.items()}
    counts = Counter(r for ids in choices.values() for r in ids)
    return {k:(vals[0] if len(vals)==1 and counts[vals[0]]==1 else None) for k,vals in choices.items()}


def review(folder, output, records):
    if audit(folder) != PIN:
        raise ValueError('unreviewed topology')
    points, entries, trees = {}, [], {}
    for key,obj in json.loads((folder/'topology.json').read_bytes()).items():
        if 'en' not in obj:
            continue
        p = s.Point(*(q-u for q,u in zip(obj['en'],ORIGIN)))
        if not AREA.covers(p):
            continue
        tags = obj['tags']
        if tags.get('entrance') and tags['entrance']!='no':
            entries.append(p)
        kind = tags.get('amenity')
        if tags.get('natural') == 'tree':
            kind = 'tree'
            trees[key] = p
        if kind in RADII:
            points[key] = (p,kind)
    data = config()
    a,b = data['edge']
    for k in data['shops']:
        entries.append(s.LineString([a,b]).interpolate((int(k)+.5)*math.dist(a,b)/data['bays']-.68))
    matched = join(trees,records)
    geo = json.loads((ROOT/'pilot.geojson').read_bytes())
    coords = next(f for f in geo['features'] if f['id']=='walk')['geometry']['coordinates']
    route = s.LineString([local(*p,0)[:2] for p in coords])
    surface, faces, roofs, types = [], [], [], []
    for kind,group in triangles(TILES):
        if kind=='wall':
            continue
        for face in group:
            if kind=='roof':
                roofs.append(s.Polygon(face[:,:2]))
            else:
                surface.append(s.Polygon(face[:,:2]))
                faces.append(face)
                types.append(kind)
    index = s.STRtree(surface)
    buildings = s.STRtree(roofs)
    doors = s.STRtree(entries)
    data = []
    accepted = []
    for key,(p,kind) in sorted(points.items()):
        flags = []
        r = RADII[kind]
        i = int(index.query(p,predicate='intersects').min())
        z = height(faces[i],[p.x,p.y])
        if len(buildings.query(p,predicate='dwithin',distance=r)):
            flags.append('shell')
        if len(doors.query(p,predicate='dwithin',distance=1.5+r)):
            flags.append('door')
        if p.distance(route) < r+1:
            flags.append('walk')
        if types[i] in ('crossing','ramp','cycle','road'):
            flags.append('transport')
        if any(p.distance(q)<r+radius for q,radius in accepted):
            flags.append('overlap')
        if not flags:
            accepted.append((p,r))
        ident = matched.get(key)
        data.append(dict(id=key,kind=kind,enu=[round(p.x,4),round(p.y,4),round(z,4)],exclude=flags,
                         inventory=ident,species=records[ident][1] if ident else None,
                         assumed_canopy_radius_m=2.1 if kind=='tree' else None))
    result = dict(source=PIN, purpose='placement review only', entries=len(entries), rows=data)
    save(output,result)
    print('Candidates',Counter(v['kind'] for v in data),'accepted',Counter(v['kind'] for v in data if not v['exclude']))
    print('Exclusions',Counter(reason for v in data for reason in v['exclude']))


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('city',type=Path)
    cli.add_argument('output',type=Path)
    cli.add_argument('--inventory',type=Path)
    args = cli.parse_args()
    review(args.city,args.output,inventory(args.inventory) if args.inventory else {})
