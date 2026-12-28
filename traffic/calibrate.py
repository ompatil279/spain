"""Reproducible local audit of BCN section inventory and independent observations."""
from argparse import ArgumentParser
from collections import Counter
from datetime import date, datetime
from pathlib import Path
import csv
import json
import math

from geospatial.integrity import digest
from simulation.frame import MADRID, geographic
from traffic.calibration import STEP, align, evaluate, observations, speeds
from traffic.segments import definitions, match, network
from traffic.calibration_report import render


def save(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False)+'\n',encoding='utf8')


def audit(args):
    folder, source = args.network, args.inventory
    files = [source/'TRANSIT_RELACIO_TRAMS.xls', source/'TRANSIT_RELACIO_TRAM_PER_ITINERARI.xls',
             folder/'eix.net.xml', folder/'network.json']
    revisions = {p.name:digest(p) for p in files}
    reviews = {}
    if args.review:
        packet = json.loads(args.review.read_bytes())
        if packet['revisions'] != revisions:
            raise ValueError('stale review, verify against the new network and inventory')
        reviews = packet['decisions']
    sections, orphan = definitions(*files[:2])
    edges = network(folder)
    mapping = match(sections, edges, reviews)
    obs = observations(args.states)
    if not obs:
        raise ValueError('no observations')
    sim = speeds(args.speeds, revisions['eix.net.xml'])
    start = args.start or min(t for t,_ in obs)
    end = args.end or max(t for t,_ in obs)+STEP
    rows, coverage, missing = align(mapping, obs, sim, start, end)
    evaluation = evaluate(rows,args.holdout)
    within = {(t,k):v for (t,k),v in obs.items() if start<=t<end}
    if not within:
        raise ValueError('no observation in selected window')
    ids = {k for t,k in within}
    states = Counter(v['state'] for v in mapping.values())
    eligible = {k for k,v in mapping.items() if v['edges']}
    for key, row in mapping.items():
        chain = row['edges']
        row['largest_gap_m'] = round(max((math.dist(edges[a].coords[-1],edges[b].coords[0])
                                          for a,b in zip(chain,chain[1:])), default=0),2)
        row['section_m'] = round(sections[key].line.length,2)
        row['candidate_m'] = round(sum(edges[k].length for k in chain),2)
    days = sorted({t.astimezone(MADRID).date() for t,k in within})
    counts = dict(inventory=len(sections),unresolved_membership=orphan,
                  window_sections=len(mapping),states=dict(states),linked=len(eligible),
                  itinerary_linked=sum(bool(mapping[k]['itineraries']) for k in eligible),
                  passenger_edges=len(edges),linked_edges=len({e for r in mapping.values() for e in r['edges']}),
                  snapshot_ids=len(ids),snapshot_only=len(ids-set(sections)),inventory_only=len(set(sections)-ids),
                  observation_slots=len({t for t,k in within}),observation_days=len(days),
                  current_categories=dict(sorted(Counter(within.values()).items())),coverage=coverage)
    manifest = dict(revisions=revisions,states=[digest(p) for p in args.states],
                    speed_source=digest(args.speeds) if args.speeds else None,
                    review=digest(args.review) if args.review else None,
                    archive_date=args.vintage.isoformat(),first_day=days[0].isoformat(),
                    last_day=days[-1].isoformat(),archive_age_days=(days[-1]-args.vintage).days,
                    start=start.isoformat(),end=end.isoformat(),holdout=args.holdout.isoformat())
    out = args.output
    out.mkdir(parents=True,exist_ok=False)
    save(out/'summary.json',dict(status='synthetic simulation',manifest=manifest,counts=counts,
                                 evaluation=evaluation))
    save(out/'links.json',mapping)
    save(out/'intervals.json',missing)
    save(out/'review.json',dict(revisions=revisions,decisions=reviews))
    with (out/'confusion.csv').open('w',encoding='utf8',newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['estimator','actual','pred_1','pred_2','pred_3','pred_4','pred_5','n','recall'])
        for name in ('model','baseline'):
            metrics = evaluation[name]
            for i,r in enumerate(metrics['confusion']):
                writer.writerow([name,i+1,*r,metrics['support'][i],metrics['recall'][i]])
    features = []
    for sid, row in mapping.items():
        err = evaluation['errors'].get(sid)
        props = dict(segment=sid,state=row['state'],edges=row['edges'],samples=err['n'] if err else 0,
                     error_rate=err['model_errors']/err['n'] if err else None,
                     baseline_error=err['baseline_errors']/err['n'] if err else None)
        coords = [geographic(e,n,0)[:2] for e,n in sections[sid].line.coords]
        features.append(dict(type='Feature',properties=props,geometry=dict(type='LineString',coordinates=coords)))
    save(out/'errors.geojson',dict(type='FeatureCollection',features=features))
    (out/"index.html").write_text(render(counts,manifest,evaluation,mapping,edges),encoding="utf8")
    return counts, evaluation


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('network',type=Path)
    cli.add_argument('inventory',type=Path)
    cli.add_argument('output',type=Path)
    cli.add_argument('--states',nargs='+',type=Path,required=True)
    cli.add_argument('--vintage',type=date.fromisoformat,required=True)
    cli.add_argument('--holdout',type=date.fromisoformat,required=True)
    cli.add_argument('--start',type=datetime.fromisoformat)
    cli.add_argument('--end',type=datetime.fromisoformat)
    cli.add_argument('--review',type=Path)
    cli.add_argument('--speeds',type=Path)
    counts, result = audit(cli.parse_args())
    print(counts, result['status'])


if __name__=='__main__':
    main()
