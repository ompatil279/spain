"""Compile a local north-up plan from the pinned OSM extract and reviewed SUMO lanes."""
import json
import math
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

from shapely.geometry import Polygon, LineString, box

from geospatial.integrity import ROOT, digest
from simulation.frame import local, from_sumo
from traffic.experiment import LANE


def build(source, folder):
    origin = json.loads((ROOT/'inputs/sources.json').read_bytes())[4]
    info = json.loads((folder/'network.json').read_bytes())
    if digest(source)!=origin['checksum'] or info['source']!=origin['checksum'] or digest(folder/'eix.net.xml')!=info['network']:
        raise ValueError('Unmatched source')
    osm = ET.parse(source)
    nodes, trees, buildings, roads, parks, labels = {}, [], [], {}, [], {}
    extent = box(-395,-360,355,215)
    for n in osm.iter('node'):
        e,north,_ = local(float(n.get('lon')),float(n.get('lat')),0)
        point = round(e,1),round(-north,1)
        nodes[n.get('id')] = point
        if n.find("tag[@v='tree']") is not None:
            trees.append(point)
    for way in osm.iter('way'):
        tags = {t.get('k'):t.get('v') for t in way.findall('tag')}
        pts = [nodes[n.get('ref')] for n in way.findall('nd') if n.get('ref') in nodes]
        if len(pts)<2 or not extent.intersects(LineString(pts)):
            continue
        if len(pts)>3 and pts[0]==pts[-1]:
            if 'building' in tags:
                buildings.append(list(Polygon(pts).simplify(.4).exterior.coords))
            elif tags.get('leisure') in ('garden','park') or tags.get('landuse')=='grass':
                parks.append(pts)
        if 'highway' not in tags or tags['highway'] in ('steps','footway','path','service','cycleway'):
            continue
        name = tags.get('name','')
        if not name:
            continue
        width = 16 if tags['highway'] in ('primary','secondary','trunk') else 10
        roads.setdefault(width,[]).append(pts)
        for a,b in zip(pts,pts[1:]):
            length = math.dist(a,b)
            if length<7:
                continue
            x,y = (a[0]+b[0])/2,(a[1]+b[1])/2
            score = math.hypot(x+48,y+145) - min(length,40)
            angle = (math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))+90)%180-90
            if name not in labels or score<labels[name][0]:
                labels[name]=[score,round(x,1),round(y,1),round(angle)]
    lanes = []
    for lane in ET.parse(folder/'eix.net.xml').iter('lane'):
        if lane.get('id').rsplit('_',1)[0]!=LANE.rsplit('_',1)[0]:
            continue
        pts = []
        for xy in lane.get('shape').split():
            e,n = from_sumo(*map(float,xy.split(',')),info['offset'],'EPSG:25831')
            pts.append((round(e,2),round(-n,2)))
        lanes.append(dict(id=lane.get('id'),points=pts,length=float(lane.get('length')),speed=float(lane.get('speed'))))
    if len(lanes)!=5 or lanes[0]['id']!=LANE:
        raise ValueError('Unexpected lane topology')
    return dict(source=origin['fetched_utc'],buildings=buildings,roads=roads,parks=parks,trees=trees,
                labels={k:v[1:] for k,v in labels.items()},lanes=lanes)


if __name__=='__main__':
    plan = build(Path(sys.argv[1]),Path(sys.argv[2]))
    (ROOT.parent/'dashboard/app/map.json').write_text(json.dumps(plan,separators=(',',':'))+'\n')
