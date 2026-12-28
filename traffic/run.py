"""Eight independent Madrid demand probes. Record each SUMO advance on the 20 Hz clock."""
from argparse import ArgumentParser
from datetime import datetime
import json
import math
from pathlib import Path
import random
import xml.etree.ElementTree as ET

from geospatial.integrity import digest
from simulation.frame import from_sumo, madrid_utc
from traffic.network import CLASSES, ROUTES, allowed

WINDOWS = {5:6,7:20,10:12,13:16,16:14,19:24,22:10,1:4}
SEED = 279
LENGTH = dict(car=4.3,ev=4.2,taxi=4.6,scooter=1.9,motorcycle=2.1,bike=1.8,
              van=5.2,truck=8.5,bus=12,emergency=5.5)


def ledger(hour, seed):
    rng = random.Random(seed*100+hour)
    pool = list(CLASSES)
    if hour==5:
        pool = ['van','truck','van','car','bike','taxi']
    elif hour in (1,22):
        pool = ['taxi','car','scooter','ev']
    elif hour in (13,19):
        pool += ['bike','taxi','motorcycle','car']*2
    rng.shuffle(pool)
    count = WINDOWS[hour]
    start = madrid_utc(datetime(2026,12,28,hour)).isoformat()
    trips = []
    for i in range(count):
        kind = pool[i%len(pool)]
        route = rng.choice(allowed(kind))
        trips.append(dict(id=f'h{hour:02d}_{i:03d}',kind=kind,route=route,
                          depart_tick=(i*1200)//count+rng.randrange(5)))
    return dict(hour=hour,start_utc=start,synthetic=True,seed=seed,trips=trips)


def routes(plan, path, *, car_emissions=False):
    root = ET.Element('routes')
    for key,cls in CLASSES.items():
        vehicle_type = ET.SubElement(root,'vType',id=key,vClass=cls,length=str(LENGTH[key]),
                      speedFactor='1',speedDev='0',sigma='0',maxSpeed='5.5' if key=='bike' else '13.88')
        if car_emissions and key == 'car':
            vehicle_type.set('emissionClass', 'HBEFA3/PC_G_EU4')
    for key,edges in ROUTES.items():
        ET.SubElement(root,'route',id=key,edges=' '.join(edges))
    for t in plan['trips']:
        ET.SubElement(root,'vehicle',id=t['id'],type=t['kind'],route=t['route'],
                      depart=str(t['depart_tick']/20),departLane='best',departSpeed='0')
    ET.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True)


def simulate(folder, output, hour, seed, protected=False):
    from traffic.crossing import Authority
    authority = Authority() if protected else None
    import traci
    import traci.constants as tc
    network = folder/'eix.net.xml'
    data = json.loads((folder/'network.json').read_bytes())
    if digest(network)!=data['network'] or data['routes']!=ROUTES:
        raise ValueError('unexpected network')
    plan = ledger(hour,seed)
    output.mkdir()
    (output/'ledger.json').write_text(json.dumps(plan,sort_keys=True),encoding='ascii')
    path = output/'trips.rou.xml'
    routes(plan,path)
    traffic = [data['signals'][k]['id'] for k in ('arago','bruc')]
    lengths = {t["id"]:LENGTH[t["kind"]] for t in plan["trips"]}
    requested = {t['id']:t['depart_tick'] for t in plan['trips']}
    delays, arrived, events = {}, set(), []
    trace = output/'frames.jsonl'
    traci.start(['sumo','-n',str(network),'-r',str(path),'--seed',str(seed),'--step-length','0.05',
                 '--lanechange.duration','3','--no-step-log','--duration-log.disable','--time-to-teleport','-1',
                 '--collision.action','warn','--collision.check-junctions','true',
                 '--log',str(output/'sumo.log')])
    pedestrian_rows = []
    try:
        for sig in traffic:
            traci.trafficlight.subscribe(sig,[tc.TL_RED_YELLOW_GREEN_STATE])
        with trace.open('w',encoding='ascii',newline='\n') as f:
            for tick in range(1,4801):
                if authority:
                    authority.before_step(traci.trafficlight,traffic,tick)
                traci.simulationStep()
                sim = traci.simulation
                if round(sim.getTime()*20)!=tick:
                    raise ValueError('clock drift')
                for vehicle in sim.getDepartedIDList():
                    delays[vehicle] = tick-1-requested[vehicle]
                    traci.vehicle.subscribe(vehicle,[tc.VAR_POSITION,tc.VAR_ANGLE,tc.VAR_SPEED,tc.VAR_SIGNALS,tc.VAR_LANE_ID])
                arrived.update(sim.getArrivedIDList())
                for reason,ids in [('collision',sim.getCollidingVehiclesIDList()),
                                   ('teleport',sim.getStartingTeleportIDList())]:
                    if ids:
                        events.append([tick,reason,sorted(ids)])
                actors = []
                for key,values in sorted(traci.vehicle.getAllSubscriptionResults().items()):
                    x,y = values[tc.VAR_POSITION]
                    e,n = from_sumo(x,y,data['offset'],'EPSG:25831')
                    if not all(math.isfinite(v) for v in (e,n)):
                        raise ValueError('invalid pose')
                    actors.append([key,round(e,3),round(n,3),round(values[tc.VAR_ANGLE],3),
                                   round(values[tc.VAR_SPEED],3),values[tc.VAR_SIGNALS],values[tc.VAR_LANE_ID]])
                signals = [traci.trafficlight.getSubscriptionResults(sig)[tc.TL_RED_YELLOW_GREEN_STATE] for sig in traffic]
                if authority:
                    people = authority.sample(tick,signals,actors,lengths)
                    pedestrian_rows.append(json.dumps([tick,people],separators=(',',':')))
                f.write(json.dumps([tick,signals,actors],separators=(',',':'))+'\n')
                if len(arrived)==len(requested) and (not authority or tick>authority.release):
                    break
    finally:
        traci.close()
    if authority:
        (output/'people.jsonl').write_bytes(('\n'.join(pedestrian_rows)+'\n').encode('ascii'))
        authority.report(output)
    return dict(hour=hour,frames=tick,hash=digest(trace),departed=len(delays),arrived=len(arrived),
                lost=sorted(set(requested)-arrived),max_delay_ticks=max(delays.values(),default=0),
                events=events,ledger=digest(output/'ledger.json'))


if __name__=='__main__':
    cli = ArgumentParser()
    cli.add_argument('network',type=Path)
    cli.add_argument('output',type=Path)
    cli.add_argument('--protected',action='store_true')
    cli.add_argument('--seed',type=int,default=SEED)
    cli.add_argument('--hours',type=int,nargs='+',choices=WINDOWS,default=list(WINDOWS))
    args = cli.parse_args()
    args.output.mkdir()
    report = []
    for hour in args.hours:
        result = simulate(args.network,args.output/f'{hour:02d}',hour,args.seed,args.protected)
        report.append(result)
        print(result,flush=True)
    (args.output/'metrics.json').write_text(json.dumps(report,indent=2),encoding='ascii')
    if any(r['lost'] or r['events'] for r in report):
        raise SystemExit('traffic review failed')
