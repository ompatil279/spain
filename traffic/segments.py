"""Join a versioned Barcelona section inventory to passenger edges in local metres."""
from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations
import json
import math
from xml.etree import ElementTree as ET

from shapely import LineString, STRtree, box

from geospatial.integrity import digest
from simulation.frame import from_sumo, local


@dataclass(frozen=True)
class Section:
    name: str
    line: LineString
    routes: tuple = ()


def definitions(segments, itineraries):
    import xlrd

    def rows(path, header):
        sheet = xlrd.open_workbook(path).sheet_by_index(0)
        if sheet.row_values(0) != header:
            raise ValueError('unexpected definition schema')
        for i in range(1, sheet.nrows):
            yield sheet.row_values(i)

    membership = defaultdict(list)
    for route, key, _ in rows(itineraries, ['Itinerari','Tram','Descripció']):
        if key:
            membership[int(key)].append(int(route))
    result = {}
    for key, name, coords in rows(segments, ['Tram','Descripció','Coordenades']):
        if int(key) != key or key in result:
            raise ValueError('duplicate or invalid section')
        points = []
        for xyz in coords.split():
            lon, lat = map(float, xyz.split(',')[:2])
            points.append(local(lon, lat, 0)[:2])
        line = LineString(points)
        if not line.is_valid or not line.length:
            raise ValueError(f'invalid section {key}')
        result[int(key)] = Section(name, line, tuple(sorted(set(membership[key]))))
    return result, sorted(set(membership)-set(result))


def network(folder):
    facts = json.loads((folder/'network.json').read_bytes())
    path = folder/'eix.net.xml'
    if digest(path)!=facts['network'] or '+zone=31' not in facts['projection']:
        raise ValueError('unverified pilot network')
    result = {}
    for edge in ET.parse(path).getroot().findall('edge'):
        if edge.get('function') or edge.get('id').startswith(':'):
            continue
        lanes = [l for l in edge.findall('lane') if 'passenger' in l.get('allow','passenger').split()
                 and 'passenger' not in l.get('disallow','').split()]
        if not lanes:
            continue
        shape = edge.get('shape') or lanes[len(lanes)//2].get('shape')
        line = LineString([from_sumo(*map(float, pt.split(',')[:2]), facts['offset'], 'EPSG:25831')
                           for pt in shape.split()])
        if line.length>=4:
            result[edge.get('id')] = line
    return result


def candidate(line, edge):
    # Project five interior points to avoid intersection-only matches.
    points = [edge.interpolate(i/10, normalized=True) for i in (1,3,5,7,9)]
    distances = [line.distance(p) for p in points]
    if max(distances)>14:
        return None
    along = [line.project(p) for p in points]
    direction = (along[-1]-along[0])/(.8*edge.length)
    if abs(direction)<.80:
        return None
    gap = sum(distances)/len(points)
    return dict(direction='forward' if direction>0 else 'reverse',
                start=round(min(along),2), end=round(max(along),2),
                distance_m=round(gap,2), length_m=round(edge.length,2),
                confidence=round(min(1,abs(direction)) * (1-gap/20),3))


def match(sections, edges, overrides=None):
    keys = list(edges)
    index = STRtree(list(edges.values()))
    if not edges:
        raise ValueError('empty network')
    window = box(min(g.bounds[0] for g in edges.values()),min(g.bounds[1] for g in edges.values()),
                 max(g.bounds[2] for g in edges.values()),max(g.bounds[3] for g in edges.values())).buffer(14)
    results = {}
    overrides = overrides or {}
    for sid, section in sections.items():
        line = section.line
        if not line.intersects(window):
            continue
        links = []
        for i in index.query(line.buffer(14)):
            key = keys[i]
            score = candidate(line, edges[key])
            if score:
                links.append(dict(edge=key, **score))
        links.sort(key=lambda r:(r['start'],r['edge']))
        forward = [x for x in links if x['direction']=='forward']
        possible = [x for x in forward if x['confidence']>=.6]
        ambiguous = set()
        for a,b in combinations(possible,2):
            common = min(a['end'],b['end'])-max(a['start'],b['start'])
            if common>.4*min(a['length_m'],b['length_m']):
                ambiguous.update([a['edge'],b['edge']])
        selected = [x for x in possible if x['edge'] not in ambiguous]
        state = ('ambiguous' if ambiguous else 'candidate' if selected else 'low_confidence'
                 if forward else 'reverse' if links else 'unmatched')
        review = overrides.get(str(sid))
        if review is not None:
            ids = review['edges']
            selected = [x for x in forward if x['edge'] in ids]
            if (not review['reason'].strip() or [x['edge'] for x in selected]!=ids or
                    any({a['edge'],b['edge']}<=ambiguous and min(a['end'],b['end'])-
                        max(a['start'],b['start'])>.4*min(a['length_m'],b['length_m'])
                        for a,b in combinations(selected,2))):
                raise ValueError('invalid manual edge sequence')
            state = 'reviewed' if selected else 'rejected'
        elif ambiguous:
            selected = []
        results[sid] = dict(name=section.name, itineraries=section.routes, state=state,
                            candidates=links, ambiguous=sorted(ambiguous), review=review,
                            edges=[x['edge'] for x in selected])
    if set(overrides)-{str(k) for k in results}:
        raise ValueError('review outside network')
    return results
