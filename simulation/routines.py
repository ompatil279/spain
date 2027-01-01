"""Deterministic synthetic plaza activities, separated from road-crossing authority."""
from dataclasses import dataclass, field
from heapq import heappop, heappush
from math import dist, atan2, degrees
from pathlib import Path
import json
import zlib
import shapely as s

from simulation.streetscape import RADII,TILES
from simulation.walk import triangles

STEP = .5
DT = .2
# name, speed m/s, patience s, travel preference
PROFILES = {
    'resident':(1.29,9,'foot'), 'student':(1.47,6,'metro'), 'tourist':(1.14,14,'foot'),
    'family':(1.04,16,'foot'), 'older':(.88,18,'bus'), 'staff':(1.28,11,'metro'),
    'jogger':(2.45,4,'foot'), 'courier':(1.62,4,'cycle'), 'shopper':(1.24,12,'bus'),
}
GOALS = {'bench':(-11.5,.5), 'photo':(-9.,-1.), 'north':(-6.,9.), 'south':(-18.,-9.),
         'books':(-24.,2.5), 'cafe':(-24.,-9.5), 'shelter':(-23.,-4.5), 'east':(-3.,2.)}
# Activity starts in the first minute of a synthetic 19:00 window.
SCHEDULE = [
    ('resident',(-5.,-8.),0,'bench','seated conversation'),
    ('student',(-20.,-7.),3,'east','phone'),
    ('tourist',(-2.,6.),0,'photo','photography'),
    ('family',(-18.,8.),2,'books','entry'),
    ('family',(-17.,8.),2,'books','entry'),
    ('older',(-19.,6.),6,'bench','seated conversation'),
    ('staff',(-12.,-9.),0,'cafe','entry'),
    ('jogger',(-4.,8.),5,'south','stretch'),
    ('courier',(-7.,-7.),9,'cafe','delivery'),
    ('shopper',(-8.,7.),8,'books','entry'),
    ('resident',(-15.,-9.),14,'north','dog walk'),
]


class Plaza:
    """Half-metre lattice confined to the west side of the pedestrian plaza."""
    def __init__(self):
        hazards = []
        for label,faces in triangles(TILES):
            if label in ('roof','cycle','road','crossing','ramp','curb'):
                for t in faces:
                    if t[:,0].min()<=1 and t[:,0].max()>=-26 and abs(t[:,1].mean())<30:
                        hazards.append(s.Polygon(t[:,:2]))
        for row in json.loads(Path('art/placements.json').read_bytes())['rows']:
            if not row['exclude']:
                hazards.append(s.Point(row['enu'][:2]).buffer(RADII[row['kind']]))
        mask = s.union_all(hazards).buffer(.42)
        s.prepare(mask)
        self.hazard_mask = mask
        self.free = {(i/2,j/2) for i in range(-48,-2) for j in range(-20,21)
                     if not mask.intersects(s.Point(i/2,j/2))}
        self.blocked = set()

    def nearest(self, p):
        return min(self.free-self.blocked,key=lambda q:(dist(p,q),q))

    def path(self, start, goal, avoid=()):
        source = self.nearest(start)
        target = self.nearest(goal)
        banned = self.blocked|set(avoid)
        if target in banned:
            return []
        queue = [(0.,0.,source)]
        costs,parents = {source:0.},{}
        while queue:
            _,cost,p = heappop(queue)
            if cost != costs[p]:
                continue
            if p==target:
                result = [p]
                while p in parents:
                    p = parents[p]
                    result.append(p)
                return result[::-1]
            for dx,dy in [(0,STEP),(STEP,0),(0,-STEP),(-STEP,0)]:
                q = (p[0]+dx,p[1]+dy)
                if q not in self.free or q in banned or costs.get(q,1e9)<=cost+STEP:
                    continue
                costs[q] = cost+STEP
                parents[q] = p
                heappush(queue,(cost+STEP+dist(q,target),cost+STEP,q))
        return []


@dataclass
class Person:
    id:int
    role:str
    pos:tuple
    start:int
    goal:str
    action:str
    state:str='scheduled'
    route:list=field(default_factory=list)
    energy:float=1.
    waited:float=0.
    until:int=0
    yaw:float=0.
    replans:int=0

    def redirect(self,grid,goal):
        self.goal = goal
        self.route = grid.path(self.pos,GOALS[goal])
        self.state = 'walk'
        self.replans += 1


def run(seconds=110, rain=None, closure=None):
    grid = Plaza()
    crowd = [Person(i,r,grid.nearest(p),t,g,a) for i,(r,p,t,g,a) in enumerate(SCHEDULE)]
    frames,log = [],[]
    occupancy = {}
    for step in range(seconds*5):
        t = step/5
        if closure and t==closure[0]:
            grid.blocked.add(closure[1])
        row = []
        for p in crowd:
            if t<p.start or p.state=='finished':
                continue
            speed, patience,_ = PROFILES[p.role]
            other = [q for q in crowd if q!=p and q.start<=t and q.state!='finished']
            if p.state=='scheduled':
                p.redirect(grid,p.goal)
            if rain is not None and rain==t and p.state=='walk' and p.role in ('tourist','shopper'):
                p.action = 'shelter'
                p.redirect(grid,'shelter')
            if any(q in grid.blocked for q in p.route):
                p.redirect(grid,p.goal)
            if p.state=='activity' and step>=p.until:
                occupancy.pop(p.goal,None)
                p.state='finished'
                log.append([t,p.id,'finished',p.goal])
                continue
            if p.state!='activity':
                if dist(p.pos,GOALS[p.goal])<.85:
                    if p.goal not in occupancy:
                        p.state='activity'
                        occupancy[p.goal] = p.id
                        p.until = step+int(5*(4 if p.action=='entry' else 7))
                        log.append([t,p.id,p.action,p.goal])
                    else:
                        p.state='queue'
                elif p.route:
                    while p.route and dist(p.pos,p.route[0])<.001:
                        p.route.pop(0)
                    if p.route:
                        target = p.route[0]
                        d = dist(p.pos,target)
                        amount = min(d,speed*DT*(.8+.2*p.energy))
                        du,dv = ((b-a)*amount/d for a,b in zip(p.pos,target))
                        candidate = p.pos[0]+du,p.pos[1]+dv
                        member = next((q for q in other if q.role=='family'),None) if p.role=='family' else None
                        separated = member and member.state not in ('finished','activity') and dist(candidate,member.pos)>2.4 and dist(candidate,member.pos)>dist(p.pos,member.pos)
                        if separated or any(dist(candidate,q.pos)<.69 for q in other):
                            p.state='yield'
                            p.waited += DT
                            if p.waited>=patience*.16:
                                occupied = {k for q in other for k in grid.free if dist(k,q.pos)<.75}
                                detour = grid.path(p.pos,GOALS[p.goal],occupied)
                                if detour:
                                    p.route=detour
                                    p.replans+=1
                                p.waited=0
                        else:
                            p.state='walk'
                            p.pos=candidate
                            p.yaw=degrees(atan2(du,dv))%360
                            p.energy=max(.2,p.energy-amount*.003)
                            p.waited=0
                else:
                    p.state='blocked'
            row.append((p.id,*p.pos,p.yaw,p.state))
        frames.append(row)
    return crowd,frames,log


def encode(frames):
    lines = []
    for i,row in enumerate(frames):
        for ident,e,n,yaw,state in row:
            lines.append(f'{i} {ident} {round(100*e)} {round(100*n)} {round(yaw*100)%36000} {int(state=="activity")}\n')
    payload = ''.join(lines).encode('ascii')
    return f'UXP1 {len(frames)} {zlib.crc32(payload)}\n'.encode('ascii')+payload


if __name__=='__main__':
    crowd,frames,log = run(seconds=60)
    if any(p.state!='finished' for p in crowd):
        raise ValueError('unresolved routine')
    (TILES.parent/'Plaza.uxpeople').write_bytes(encode(frames))
    info = dict(synthetic=True,window='19:00',events=log,
                agents=[dict(id=p.id,role=p.role,goal=p.goal,preference=PROFILES[p.role][2],
                             energy=round(p.energy,3),replans=p.replans-1) for p in crowd])
    Path('docs/evidence/12-plaza.json').write_text(json.dumps(info,indent=2)+'\n',encoding='ascii')
