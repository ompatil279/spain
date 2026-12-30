"""Bake alternative west-corner tiles. Never edit the verified greybox."""
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

from art.kit import config, generate

ROOT = Path(__file__).resolve().parents[1]/'simulation/UrbanX/Content/UrbanXData'


def patch(folder, out):
    data = config()
    a,b = data['edge']
    length = math.dist(a,b)
    dx,dy = [(end-start)/length for start,end in zip(a,b)]

    def xyz(x,y,z):
        return [round(a[0]+dx*x-dy*y,5), round(a[1]+dy*x+dx*y,5), round(z,5)]

    def on_edge(p):
        x,y = p[0]-a[0],p[1]-a[1]
        return abs(dx*y-dy*x)<.001 and -.001 <= x*dx+y*dy <= length+.001

    if out.exists():
        raise FileExistsError('use an empty output path')
    parts = generate(data)
    with TemporaryDirectory(dir=out.parent) as tmp:
        build = Path(tmp)/'Corner'
        build.mkdir()
        for j in (-1,0):
            name = f'E-1_N{j}.json'
            tile = json.loads((folder/name).read_bytes())
            ids = tile['faces']['wall']
            kept = []
            for i in range(0,len(ids),3):
                if not all(on_edge(tile['vertices'][k]) for k in ids[i:i+3]):
                    kept.extend(ids[i:i+3])
            if len(ids)-len(kept) != 36:
                raise ValueError('frontage changed, inspect before cutting')
            tile['faces']['wall'] = kept
            tile['yaw'] = math.degrees(math.atan2(dx,dy))
            tile['instances'] = {}
            tile['signs'] = []
            for part in parts:
                point = xyz(*part.center)
                if math.floor(point[1]/64) == j:
                    # Local X faces along the frontage. Local Y points out of the lot.
                    key = part.slot+('_solid' if part.solid else '')
                    if part.group in ('cafe','books'):
                        key = part.group+'_counter_solid'
                    tile['instances'].setdefault(key,[]).append(point+list(part.size))
            for k,text in data['shops'].items():
                point = xyz((int(k)+.5)*length/data['bays'],-.26,max(data['ground'])+3.65)
                if math.floor(point[1]/64) == j:
                    tile['signs'].append(dict(label=text,position=point))
            (build/name).write_text(json.dumps(tile,separators=(',',':')),encoding='ascii')
        build.rename(out)


if __name__ == '__main__':
    patch(ROOT/'Grey',ROOT/'Corner')
