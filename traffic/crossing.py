"""Synthetic protected pedestrian phase. Always run against fresh, empty SUMO state."""
from dataclasses import dataclass
from itertools import combinations
from math import ceil, cos, dist, radians, sin
import json

# OSM centrelines translated to the pilot frame. No curb heights inferred.
PATHS = {
    '1185524854': [(-87.96,88.29),(-89.69,90.03),(-95.07,95.44),(-102.34,103.04)],
    '1192962000': [(-99.68,-97.82),(-96.01,-94.37),(-92.61,-90.92)],
}


def length(path):
    return sum(dist(a,b) for a,b in zip(path,path[1:]))


def point(path, distance):
    for a,b in zip(path,path[1:]):
        segment = dist(a,b)
        if distance <= segment:
            return tuple(x+(y-x)*distance/segment for x,y in zip(a,b))
        distance -= segment
    return path[-1]


@dataclass
class Passage:
    actor: str
    way: str
    start: int
    end: int
    speed: float


def plan():
    events = []
    for way,path in PATHS.items():
        for i in range(10):
            # Faster entrants first. Headway >=1.2 m at the slowest speed.
            speed = 1.45-i*.05
            start = 20+24*i
            end = start+ceil(length(path)/speed*20)
            events.append(Passage(f'p{way}_{i}',way,start,end,speed))
    return events


def intersects_car(p, actor, vehicle_length):
    _,e,n,yaw,*_ = actor
    theta = radians(yaw)
    u,v = p[0]-e,p[1]-n
    along = u*sin(theta)+v*cos(theta)
    lateral = u*cos(theta)-v*sin(theta)
    return -vehicle_length-.36 <= along <= .36 and abs(lateral) <= 1.66


class Authority:
    def __init__(self):
        self.events = plan()
        self.release = max(event.end for event in self.events)+40
        self.violations = []

    def before_step(self, lights, ids, tick):
        if tick==1:
            for key in ids:
                lights.setRedYellowGreenState(key,'r'*len(lights.getRedYellowGreenState(key)))
        if tick==self.release:
            for key in ids:
                lights.setProgram(key,'0')
                lights.setPhase(key,0)

    def sample(self, tick, signals, actors, lengths):
        people = {}
        for event in self.events:
            if not event.start<=tick<=event.end:
                continue
            path = PATHS[event.way]
            p = point(path,(tick-event.start)*event.speed/20)
            people[event.actor] = p
            if any(set(s)!={'r'} for s in signals):
                self.violations.append([tick,event.actor,'priority'])
            for car in actors:
                if intersects_car(p,car,lengths[car[0]]):
                    self.violations.append([tick,event.actor,car[0],'clipping'])
        for a,b in combinations(people,2):
            if dist(people[a],people[b])<.65:
                self.violations.append([tick,a,b,'separation'])
        return people

    def report(self, folder):
        result = dict(synthetic=True,release_tick=self.release,events=[vars(e) for e in self.events],
                      violations=self.violations,curb_heights_verified=False)
        (folder/'crossings.json').write_text(json.dumps(result,indent=2)+'\n',encoding='ascii')
        if self.violations:
            raise ValueError(self.violations[:5])
