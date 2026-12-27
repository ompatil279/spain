"""Flag positions outside the greybox transport masks before visual replay."""
from collections import Counter
import json
from pathlib import Path
from argparse import ArgumentParser
import shapely as s

from simulation.streetscape import TILES
from simulation.walk import triangles


def inspect(root):
    groups = {}
    for key,faces in triangles(TILES):
        if key not in ('roof','wall'):
            groups.setdefault(key,[]).extend(s.polygons(faces[:,:,:2]))
    indexes = {key:s.STRtree(polys) for key,polys in groups.items()}
    counts = {}
    example = {}
    for path in sorted(root.glob('*/frames.jsonl')):
        plan = json.loads((path.parent/'ledger.json').read_bytes())
        kinds = {t['id']:t['kind'] for t in plan['trips']}
        rows = []
        for line in path.open():
            tick,_,actors = json.loads(line)
            rows.extend((k,e,n,tick) for k,e,n,*_ in actors)
        points = s.points([(e,n) for _,e,n,_ in rows])
        types = ['outside']*len(rows)
        for label,index in indexes.items():
            for i in index.query(points,predicate='intersects')[0]:
                types[i] = label
        for (key,e,n,tick),mask in zip(rows,types):
            mode = 'bike' if kinds[key]=='bike' else 'motor'
            counts.setdefault(mode,Counter())[mask] += 1
            example.setdefault(mode+'_'+mask,[key,tick,e,n])
    return dict(counts=counts,first_sample=example)


if __name__=='__main__':
    cli = ArgumentParser()
    cli.add_argument('run',type=Path)
    cli.add_argument('output',type=Path)
    args = cli.parse_args()
    result = inspect(args.run)
    print(result['counts'])
    args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='ascii')
