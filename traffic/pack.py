"""Compile one approved-for-review synthetic trace into bounded ASCII replay blocks."""
from pathlib import Path
from argparse import ArgumentParser
import json
import zlib
from traffic.review import validate
from traffic.network import CLASSES
from traffic.run import LENGTH

OUTPUT = Path(__file__).resolve().parents[1]/'simulation/UrbanX/Content/UrbanXData/Traffic'


def pack(root, out):
    entry, = [r for r in json.loads((root/'metrics.json').read_bytes()) if r['hour']==19]
    src = root/'19'
    if entry['events'] or entry['lost'] or entry['frames']>4800:
        raise ValueError('replay rejected')
    validate(src,entry)
    trips = json.loads((src/'ledger.json').read_bytes())['trips']
    registry = {v['id']:(i,v['kind']) for i,v in enumerate(trips)}
    frames = []
    for line in (src/'frames.jsonl').read_bytes().splitlines():
        tick,lights,actors = json.loads(line)
        rows = [f'{tick} {lights[0]} {lights[1]} {len(actors)}']
        for key,e,n,yaw,speed,signals,lane in actors:
            ident,kind = registry[key]
            values = (ident,list(CLASSES).index(kind),round(100*LENGTH[kind]),
                      round(100*e),round(100*n),round(100*yaw)%36000,round(speed*100),signals)
            rows.append(' '.join(map(str,values)))
        frames.append('\n'.join(rows)+'\n')
    out.mkdir(exist_ok=False)
    for index in range(0,len(frames),600):
        block = ''.join(frames[index:index+600]).encode('ascii')
        head = f'UX11 {index+1} {min(len(frames)-index,600)} {zlib.crc32(block)}\n'
        (out/f'{index//600}.uxtraffic').write_bytes(head.encode('ascii')+block)


if __name__=='__main__':
    cli = ArgumentParser()
    cli.add_argument('root',type=Path)
    cli.add_argument('destination',type=Path,nargs='?',default=OUTPUT)
    args = cli.parse_args()
    pack(args.root,args.destination)
