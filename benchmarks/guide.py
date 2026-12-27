"""Unconstrained player rehearsal notes. No code in Unreal reads this path."""
from itertools import pairwise
import json
from math import dist
from pathlib import Path

from shapely import LineString, Point
from simulation.routines import run
from simulation.streetscape import RADII

MARKS = [
    (0,-26.975,-9.692,'start inside the west cafe facing east'),
    (4,-21.978,-9.529,'clear the door and turn left'),
    (10,-19.3,-4.4,'look back at the shop thresholds'),
    (15,-18.4,.8,'look up along the western frontage'),
    (22,-16.5,8.2,'check shutters and upper rails'),
    (30,-11.,4.,'look southwest towards the plaza'),
    (38,-3.5,2.5,'yield to plaza users'),
    (45,3.6,-2.1,'turn toward Consell de Cent'),
    (52,10.2,3.1,'look back to the junction'),
    (60,15.6,8.9,'frame the chamfer looking west'),
]


def route():
    rows=[]
    for a,b in pairwise(MARKS):
        speed=dist(a[1:3],b[1:3])/(b[0]-a[0])
        if speed>1.5:
            raise ValueError('over walking limit')
        for tick in range(a[0]*5,b[0]*5):
            f=(tick/5-a[0])/(b[0]-a[0])
            rows.append(tuple(x+(y-x)*f for x,y in zip(a[1:3],b[1:3])))
    rows.append(MARKS[-1][1:3])
    return rows


def review():
    rows=route()
    people=run(60)[1]
    hazards=[]
    for i,frame in enumerate(people):
        for actor in frame:
            if dist(actor[1:3],rows[i])<.8:
                hazards.append((i/5,actor[0]))
    line=LineString(rows)
    for obj in json.loads(Path('art/placements.json').read_bytes())['rows']:
        if not obj['exclude'] and line.distance(Point(obj['enu'][:2])) < RADII[obj['kind']]+.45:
            hazards.append(obj['id'])
    return dict(candidate_only=True,seed=279,eye_height_m=1.6,distance_m=round(line.length,3),
                instructions=MARKS,conflicts=hazards)


if __name__=='__main__':
    result=review()
    print(result)
    if result['conflicts']:
        raise SystemExit(1)
    Path('docs/evidence/15-guide.json').write_text(json.dumps(result,indent=2)+'\n',encoding='ascii')
