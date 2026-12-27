"""Bind controlled pedestrian events to the *same* vehicle and traffic light frames."""
from pathlib import Path
from argparse import ArgumentParser
from math import atan2,degrees
import json
import zlib
from traffic.pack import OUTPUT
from traffic.network import CLASSES
from traffic.run import LENGTH
from traffic.review import validate
from traffic.crossing import Authority


def paired(run, out):
    entry, = json.loads((run/'metrics.json').read_bytes())
    folder = run/'19'
    if entry['hour']!=19 or entry['events'] or entry['lost'] or entry['frames']!=2196:
        raise ValueError('expected the protected evening run')
    validate(folder,entry)
    authority = Authority()
    events = json.loads((folder/'crossings.json').read_bytes())
    if events['violations'] or events['events']!=[vars(e) for e in authority.events]:
        raise ValueError('unexpected pedestrian schedule')
    vehicles = json.loads((folder/'ledger.json').read_bytes())['trips']
    types = {t['id']:(i,t['kind']) for i,t in enumerate(vehicles)}
    lengths = {key:LENGTH[kind] for key,(_,kind) in types.items()}
    people = {event.actor:32+i for i,event in enumerate(authority.events)}
    frames = []
    previous = {}
    positions = (folder/'people.jsonl').read_bytes().splitlines()
    for record,ped_record in zip((folder/'frames.jsonl').read_bytes().splitlines(),positions,strict=True):
        tick,lights,actors = json.loads(record)
        step,peds = json.loads(ped_record)
        expected = authority.sample(tick,lights,actors,lengths)
        if step!=tick or expected!={key:tuple(pos) for key,pos in peds.items()} or authority.violations:
            raise ValueError(f'unsafe or unpaired tick {tick}')
        rows = [f'{tick} {lights[0]} {lights[1]} {len(actors)+len(peds)}']
        for key,e,n,yaw,speed,signals,_ in actors:
            ident,kind = types[key]
            values = (ident,list(CLASSES).index(kind),round(100*lengths[key]),
                      round(100*e),round(100*n),round(100*yaw)%36000,round(speed*100),signals)
            rows.append(' '.join(map(str,values)))
        for key,(e,n) in sorted(peds.items()):
            event = authority.events[people[key]-32]
            if key in previous:
                x,y = previous[key]
                heading = degrees(atan2(e-x,n-y))
            else:
                x,y = json.loads(positions[tick])[1][key]
                heading = degrees(atan2(x-e,y-n))
            previous[key] = e,n
            rows.append(f'{people[key]} 10 60 {round(100*e)} {round(100*n)} {round(100*heading)%36000} {round(100*event.speed)} 0')
        frames.append('\n'.join(rows)+'\n')
    out.mkdir(exist_ok=False)
    for index in range(0,len(frames),600):
        block = ''.join(frames[index:index+600]).encode('ascii')
        head = f'UX11 {index+1} {min(len(frames)-index,600)} {zlib.crc32(block)}\n'
        (out/f'{index//600}.uxtraffic').write_bytes(head.encode('ascii')+block)


if __name__=='__main__':
    cli = ArgumentParser()
    cli.add_argument('root',type=Path)
    cli.add_argument('destination',type=Path,nargs='?',default=OUTPUT.parent/'Protected')
    args = cli.parse_args()
    paired(args.root,args.destination)
