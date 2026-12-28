"""Experimental synthetic lane closure, with immutable within-pair trip manifests."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
from statistics import mean, median
import subprocess

from geospatial.integrity import digest
from traffic.run import ledger,routes
from traffic.network import ROUTES

LANE = '1408524841#1_0'
WARMUP,MEASURE,CLEAR = 5,60,175
SEEDS = [279,280,281,282,283]


def percentile95(xs):
    return sorted(xs)[math.ceil(.95*len(xs))-1]


def metrics(wanted, inserted, completed, rejected, teleports, queue, wait, spill):
    if not set(completed)<=set(inserted)<=set(wanted) or set(rejected)&set(inserted):
        raise ValueError('inconsistent ledger')
    return dict(requested=len(wanted),inserted=len(inserted),completed=len(completed),
                unfinished=len(inserted)-len(completed),rejected=len(rejected),
                uninserted=len(set(wanted)-set(inserted)-set(rejected)),
                teleported=len(teleports),completion=len(completed)/len(wanted),
                median_time_s=median(completed.values()) if completed else None,
                mean_wait_s=wait/len(inserted) if inserted else None,queue_p95_m=percentile95(queue),
                boundary_spill_samples=spill,samples=len(queue),
                missing_ids=sorted(set(wanted)-set(completed)))


def run(folder, root, seed, close, name, observer=None, *, shifted=None):
    import traci
    data=json.loads((folder/'network.json').read_bytes())
    network=folder/'eix.net.xml'
    if data['network']!=digest(network):
        raise ValueError('network changed')
    dest=root/name
    dest.mkdir()
    plan=ledger(19,seed)
    extra = []
    if shifted is not None:
        eligible = {t['id'] for t in plan['trips'] if t['kind']=='car' and t['route']=='arago'}
        if not set(shifted) <= eligible or len(set(shifted)) != len(shifted):
            raise ValueError('ineligible reassignment')
        extra = ['--tripinfo-output',str(dest/'trip.xml'),'--device.emissions.probability','1']
        for trip in plan['trips']:
            if trip['id'] in shifted:
                trip.update(kind='bike',route='cycle')
        (dest/'ledger.json').write_text(json.dumps(plan,sort_keys=True))
    for trip in plan['trips']:
        trip['depart_tick']+=WARMUP*20
    xml=dest/'input.rou.xml'
    routes(plan,xml,car_emissions=shifted is not None)
    wanted={t['id']:t['depart_tick']/20 for t in plan['trips']}
    inserted,completed={},{}
    teleports=set()
    q=[]
    wait=spill=0
    reroutes=Counter()
    traci.start(['sumo','-n',str(network),'-r',str(xml),'--seed',str(seed),'--step-length','0.05',
                 '--no-step-log','--duration-log.disable','--time-to-teleport','-1',
                 '--lanechange.duration','3','--collision.action','warn','--collision.check-junctions','true',
                 '--log',str(dest/'sumo.log'),*extra])
    try:
        source=LANE.rsplit('_',1)[0]
        lanes=[source+'_'+str(i) for i in range(traci.edge.getLaneNumber(source))]
        if LANE not in lanes or len(lanes)!=5:
            raise ValueError('approach changed')
        lengths={k:traci.lane.getLength(k) for k in lanes}
        for tick in range(1,20*(WARMUP+MEASURE+CLEAR)+1):
            if close and tick==WARMUP*20+1:
                traci.lane.setAllowed(LANE,['authority'])
            traci.simulationStep()
            simulation=traci.simulation
            now=tick/20
            for actor in simulation.getDepartedIDList():
                inserted[actor]=now-.05
                # Re-evaluate both arms identically, including the baseline.
                initial=tuple(traci.vehicle.getRoute(actor))
                traci.vehicle.rerouteTraveltime(actor)
                final=tuple(traci.vehicle.getRoute(actor))
                if initial!=final:
                    reroutes[actor]+=1
                if list(final) not in ROUTES.values():
                    raise ValueError('reroute outside review corridors')
            for actor in simulation.getArrivedIDList():
                completed[actor]=now-wanted[actor]
            teleports.update(simulation.getStartingTeleportIDList())
            if simulation.getCollidingVehiclesIDList():
                raise ValueError('collision')
            if close and tick>WARMUP*20 and traci.lane.getLastStepVehicleNumber(LANE):
                raise ValueError('closed lane entered')
            if tick%20==0 and WARMUP<now<=WARMUP+MEASURE:
                back=0.
                for lane in lanes:
                    for actor in traci.lane.getLastStepVehicleIDs(lane):
                        if traci.vehicle.getSpeed(actor)<.1:
                            rear=traci.vehicle.getLanePosition(actor)-traci.vehicle.getLength(actor)
                            back=max(back,lengths[lane]-max(0.,rear))
                q.append(round(back,3))
                spill+=int(back>=min(lengths.values())-1)
            if tick%10==0:
                wait+=.5*sum(traci.vehicle.getSpeed(actor)<.1 for actor in traci.vehicle.getIDList())
            ending = now>WARMUP+MEASURE and simulation.getMinExpectedNumber()==0
            if observer and (tick%10==0 or ending):
                observer(tick, traci, data, len(completed), q[-1] if q and now<=WARMUP+MEASURE else None)
            if ending:
                break
    finally:
        traci.close()
    report=metrics(wanted,inserted,completed,set(),teleports,q,wait,spill)
    report.update(reroutes=sum(reroutes.values()),seed=seed,closed=close,input=digest(xml))
    if shifted is not None:
        from xml.etree import ElementTree as ET
        info = ET.parse(dest/'trip.xml').findall('tripinfo')
        if {x.get('id') for x in info} != set(completed):
            raise ValueError('trip output mismatch')
        modes = {t['id']:t['kind'] for t in plan['trips']}
        report.update(journey_s=completed, modes=modes,
                      car_co2_g=round(sum(float(x.find('emissions').get('CO2_abs'))
                                      for x in info if modes[x.get('id')]=='car')/1000, 3),
                      bike_km=round(sum(float(x.get('routeLength')) for x in info
                                        if modes[x.get('id')]=='bike')/1000, 4))
    return report


def delta(a,b):
    if a['input']!=b['input'] or a['seed']!=b['seed']:
        raise ValueError('unpaired inputs')
    keys=['completion','median_time_s','queue_p95_m','mean_wait_s','boundary_spill_samples']
    result={k:round(b[k]-a[k],6) if None not in (a[k],b[k]) else None for k in keys}
    result['survivor_bias']=bool(b['completed']<a['completed'] and result['median_time_s'] is not None
                                 and result['median_time_s']<0)
    return result


def experiment(folder,root):
    root.mkdir()
    rows=[]
    for seed in SEEDS:
        base=run(folder,root,seed,False,f'baseline{seed}')
        if seed==SEEDS[0] and base!=run(folder,root,seed,False,'control'):
            raise ValueError('no-change pair mismatch')
        closed=run(folder,root,seed,True,f'closure{seed}')
        rows.append(dict(baseline=base,closure=closed,delta=delta(base,closed)))
        print(seed,rows[-1]['delta'],flush=True)
    spread={}
    for key in rows[0]['delta']:
        if key=='survivor_bias':
            continue
        values=[r['delta'][key] for r in rows if r['delta'][key] is not None]
        if values:
            spread[key]=dict(n=len(values),mean=mean(values),low=min(values),high=max(values))
    summary=dict(experimental=True,lane=LANE,closed_at_s=WARMUP,windows_s=[WARMUP,MEASURE,CLEAR],
                 network=digest(folder/'eix.net.xml'),no_change_matched=True,
                 version=subprocess.check_output(['sumo','--version'],text=True).splitlines()[0],
                 pairs=rows,spread=spread)
    (root/'pairs.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='ascii')


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('network',type=Path)
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    experiment(args.network,args.output)
