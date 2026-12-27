"""Independently inspect SUMO traces and compare two runs, including signal changes."""
from argparse import ArgumentParser
from collections import Counter
import json
import math
from pathlib import Path

from geospatial.integrity import digest
from traffic.run import WINDOWS, ledger
from traffic.network import ROUTES


def validate(folder, expected):
    trace = folder/'frames.jsonl'
    plan = json.loads((folder/'ledger.json').read_bytes())
    if plan!=ledger(expected['hour'],plan['seed']) or digest(trace)!=expected['hash'] or digest(folder/'ledger.json')!=expected['ledger']:
        raise ValueError('unexpected run payload')
    requested = {t['id']: t for t in plan['trips']}
    seen, live = set(), {}
    changes = [0,0]
    previous = None
    largest = 0
    with trace.open() as stream:
        for seq,line in enumerate(stream,1):
            tick,signals,actors = json.loads(line)
            if tick!=seq or len(signals)!=2 or any(not s or set(s)-set('rRyYgGoOu') for s in signals):
                raise ValueError('bad clock or lights')
            if previous:
                for i, state in enumerate(signals):
                    changes[i] += int(previous[i]!=state)
            previous = signals
            now = {}
            for key,e,n,yaw,speed,flags,lane in actors:
                if key in now or key not in requested or (key in seen and key not in live):
                    raise ValueError('invalid lifecycle')
                if not lane.startswith(':') and lane.rsplit('_',1)[0] not in ROUTES[requested[key]['route']]:
                    raise ValueError('off route')
                if not 0<=yaw<=360 or not 0<=speed<=14 or not all(math.isfinite(x) for x in (e,n)):
                    raise ValueError('pose out of range')
                if key in live:
                    largest = max(largest,math.dist((e,n),live[key]))
                seen.add(key)
                now[key] = (e,n)
            live = now
    if largest > .85:
        raise ValueError('discontinuous vehicle pose')
    if live or seen!=set(requested) or seq!=expected['frames'] or not all(changes):
        raise ValueError('incomplete window')
    return dict(changes=changes,largest_step_m=round(largest,4),classes=Counter(t['kind'] for t in plan['trips']))


def compare(first,second):
    a,b = [json.loads((p/'metrics.json').read_bytes()) for p in (first,second)]
    if a!=b or [w['hour'] for w in a]!=list(WINDOWS):
        raise ValueError('unequal or missing runs')
    for row in a:
        if row['lost'] or row['events'] or row['arrived']!=WINDOWS[row['hour']]:
            raise ValueError('loss or incident')
        results = [validate(p/f"{row['hour']:02d}",row) for p in (first,second)]
        if results[0]!=results[1]:
            raise ValueError('replay mismatch')
        row.update(results[0])
    return a


if __name__=='__main__':
    cli = ArgumentParser()
    for name in ('first','second','output'):
        cli.add_argument(name,type=Path)
    args = cli.parse_args()
    result = compare(args.first,args.second)
    args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='ascii')
    print('Largest step per window', [r['largest_step_m'] for r in result])
