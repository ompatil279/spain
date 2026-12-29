"""Review real player traces. Never synthesize missing runtime measurements."""
import argparse
import csv
from pathlib import Path
from math import dist, isfinite,ceil
import json
import hashlib


def read(path, seconds, resolution=None):
    with path.open(encoding='utf-8-sig',newline='') as stream:
        frames = [{k:float(v) for k,v in row.items()} for row in csv.DictReader(stream)]
    if not frames or frames[-1]['elapsed_s']<seconds or 'interrupted' in path.name:
        raise ValueError('incomplete capture')
    total = 0
    drift = 0.0
    times = []
    points = []
    previous = None
    for row in frames:
        if not all(isfinite(x) for x in row.values()):
            raise ValueError('non-finite sample')
        if row['seed']!=279 or row['rate']!=1 or row['frozen'] or row['frame_ms']<=0:
            raise ValueError('clock changed')
        if row['view']!=frames[0]['view'] or row['weather']!=frames[0]['weather']:
            raise ValueError('scenario switched')
        if (resolution or seconds==90) and (row['width'],row['height'])!=(resolution or (1920,1080)):
            raise ValueError('resolution mismatch')
        t = row['elapsed_s']
        drift=max(drift,abs((row['tick']-frames[0]['tick'])*.05-(t-frames[0]['elapsed_s'])))
        if drift>.25 or row['tick']<0 or not row['tick'].is_integer() or (previous and row['tick']<previous['tick']):
            raise ValueError('pause, seek or drift')
        delta=t-(previous['elapsed_s'] if previous else 0)
        if delta<=0 or abs(delta*1000-row['frame_ms'])>.01:
            raise ValueError('missing frame')
        pos = (row['e_m'],row['n_m'])
        if previous:
            step=dist(pos,(previous['e_m'],previous['n_m']))
            if step>2.0*delta+.09:
                raise ValueError('position jump')
            total+=step
        if t >= len(points):
            points.append(pos)
        previous=row
        times.append(row['frame_ms'])
    if total<seconds*.4 or len(points)<seconds+1:
        raise ValueError('insufficient movement or cadence')
    ordered=sorted(times)
    p50,p95,p99=(ordered[ceil(q*len(times))-1] for q in (.5,.95,.99))
    return dict(count=len(times),p50_ms=p50,p99_ms=p99,max_drift_s=round(drift,6),
                distance_m=round(total,2),p95_ms=p95,over_50ms=sum(v>50 for v in times),
                worst_ms=max(times),peak_process_ram_bytes=max(r['ram_bytes'] for r in frames),
                scenario=[frames[0]['view'],frames[0]['weather']],position_samples=points,
                digest=hashlib.sha256(path.read_bytes()).hexdigest())


def compare(paths,seconds=90):
    if len(paths)!=(3 if seconds==90 else 2):
        raise ValueError('need three profiles or two takes')
    reports = [read(p,seconds) for p in paths]
    if len({r['digest'] for r in reports})!=len(paths):
        raise ValueError('duplicate evidence')
    if seconds==90 and len({tuple(r['scenario']) for r in reports})!=1:
        raise ValueError('inconsistent benchmark settings')
    if seconds==60 and not (reports[0]['scenario']==[0,0] and reports[1]['scenario'][0]==2 and reports[1]['scenario'][1]>=3):
        raise ValueError('expected clear morning followed by wet dusk')
    for r in reports[1:]:
        offsets=[dist(a,b) for a,b in zip(reports[0]['position_samples'],r['position_samples'])]
        if max(offsets)>1.5:
            raise ValueError('different walking routes')
    return dict(runs=reports,frame_target_met=all(r['p95_ms']<33.3 for r in reports) if seconds==90 else None)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--seconds',type=int,choices=(60,90),default=90)
    cli.add_argument('files',nargs='+',type=Path)
    a=cli.parse_args()
    print(json.dumps(compare(a.files,a.seconds),indent=2))
