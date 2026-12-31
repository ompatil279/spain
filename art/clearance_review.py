"""Render the measured C++ clearance trace in a standalone review page."""
import csv
from pathlib import Path
import sys

from art.kit import generate, config


def review(rows):
    if len(rows)!=133 or any(r['tick']!=i for i,r in enumerate(rows)):
        raise ValueError('expected the complete 20 Hz doorway probe')
    bypass=all(r['blocked'] for r in rows)
    ox,oy=(-55,162) if bypass else (-108,315)
    if bypass:
        rows=rows[:115]  # first arrival, before the second visitor also yields
    title='Customer takes the inside detour' if bypass else 'Customer yields at the doorway'
    note=('The pedestrian stays in place. The customer shifts 20 cm toward the street and rejoins the queue.'
          if bypass else 'The pedestrian clears the doorway after 3 seconds.')
    kit=generate(config())
    counter,=[p for p in kit if p.group=='cafe']
    cx,cy,cz=counter.center
    wall=[]
    for part in kit:
        x,y,z=part.center
        a,b,h=part.size
        if part.solid and z-h/2<cz<z+h/2:
            wall.append(f'<rect x="{100*(x-cx-a/2)}" y="{100*(cy-y-b/2)}" width="{100*a}" height="{100*b}" fill="#607376"/>')
    def path(data):
        return ' '.join(f"{r['x']},{r['y']}" for r in data)
    def panel(index,title):
        row=rows[index]
        x,y=row['x'],row['y']
        obstacle=''
        if row['blocked']:
            obstacle=f'<circle cx="{ox}" cy="{oy}" r="75" fill="#edb748" fill-opacity=".14" stroke="#b07615" stroke-dasharray="6 5"/><circle cx="{ox}" cy="{oy}" r="34" fill="#dc8d1b"/>'
        return f"""<section><h2>{title} <small>{index/20:.2f} s</small></h2>
        <svg viewBox="-205 0 300 500"><rect x="-165" y="0" width="250" height="315" fill="#dfe8df"/>
        {''.join(wall)}
        <text x="0" y="11" font-size="14" text-anchor="middle" fill="white">Counter</text>
        <polyline points="{path(rows)}" fill="none" stroke="#9caeab" stroke-width="3" stroke-dasharray="6 6"/>
        <polyline points="{path(rows[:index+1])}" fill="none" stroke="#087e76" stroke-width="4"/>
        {obstacle}<circle cx="{x}" cy="{y}" r="30" fill="#087e76" stroke="white" stroke-width="3"/>
        <text x="-55" y="486" font-size="13" text-anchor="middle" fill="#40585c">Street</text></svg></section>"""
    gap=min(((r['x']-ox)**2+(r['y']-oy)**2)**.5 for r in rows if r['blocked'])
    return f"""<!doctype html><meta charset="utf-8"><title>URBANX • Queue test</title>
<style>body{{background:#102d37;color:#faf9ef;font:18px Arial,sans-serif;margin:30px 42px}}
header,main,footer,h2{{display:flex;align-items:center;justify-content:space-between}}
header{{color:#91e4d2;font-size:15px;letter-spacing:2px}}h1{{font-size:34px;margin:14px 0 22px}}
section{{width:32%;background:#f7f5ec;color:#163b44;border-radius:12px;overflow:hidden}}
h2{{font-size:20px;margin:17px 19px}}small{{font-size:16px;color:#466065}}svg{{width:100%;height:415px;display:block}}
footer{{margin-top:22px;font-size:17px}}p{{font-size:15px;color:#bfd6d6}}</style>
<header>URBANX / GIRONA CAFÉ <span>OFFLINE C++ TEST · 20 Hz</span></header>
<h1>{title}</h1>
<main>{panel(48,'Yield') if bypass else panel(0,'Approach')}{panel(62,'Bypass') if bypass else panel(60,'Waiting')}{panel(len(rows)-1,'At counter' if bypass else 'Inside')}</main>
<footer><span style="color:#6fe7d7">● Customer</span><span style="color:#ffc668">● Stationary pedestrian</span>
<span>Closest centres <b>{gap:.1f} cm</b></span><span>Stopped <b>{rows[-1]['waited']/20:.2f} s</b></span></footer>
<p>{note} The dashed circle marks 75 cm.</p>"""


if __name__=='__main__':
    with open(sys.argv[1],newline='') as f:
        samples=[{k:float(v) for k,v in row.items()} for row in csv.DictReader(f)]
    Path(sys.argv[2]).write_text(review(samples),encoding='utf8')
