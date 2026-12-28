"""Standalone audit page. No raw observation rows, client keys or external tiles."""
from datetime import datetime
from html import escape
import json
from pathlib import Path

from simulation.frame import MADRID

PLAN = Path(__file__).resolve().parents[1]/'dashboard/app/map.json'


def path(points):
    return 'M'+'L'.join(f'{x:.1f},{y:.1f}' for x,y in points)


def render(counts, manifest, result, mapping, edges):
    plan = json.loads(PLAN.read_bytes())
    blocks = ''.join(path(p)+'Z' for p in plan['buildings'])
    streets = ''.join(f'<path d="{"".join(path(p) for p in lines)}" stroke-width="{w}"/>'
                      for w,lines in plan['roads'].items())
    trees = ''.join(f'<circle cx="{x}" cy="{y}" r="1.6"/>' for x,y in plan['trees'])
    labels = ''.join(f'<text transform="translate({x} {y}) rotate({angle})">{escape(name)}</text>'
                     for name,(x,y,angle) in plan['labels'].items()
                     if name in ('Carrer de Girona','Carrer del Bruc','Carrer de Bailèn',
                                 'Carrer del Consell de Cent','Carrer de València','Carrer de la Diputació'))
    layers = []
    for sid, link in mapping.items():
        errors = result['errors'].get(sid)
        color = '#8a9398'
        if errors:
            color = '#a74912' if errors['model_errors'] else '#007662'
        elif result['status']=='insufficient':
            color = '#175ecb' if sid==274 else '#38897d'
        for eid in link['edges']:
            d = path([(e,-n) for e,n in edges[eid].coords])
            title = escape(f"Section {sid} · {eid}")
            layers.append(f'<path d="{d}" stroke="{color}" stroke-width="{5 if sid==274 else 3}"><title>{title}</title></path>')
    sample = mapping.get(274)
    focus = ''
    if sample and sample['edges']:
        focus = f"""<section><small>SECTION 274 · ARAGÓ</small><h2>{len(sample['edges'])} directed edges</h2>
        <p>Largest gap between consecutive edges <b>{sample['largest_gap_m']:.1f} m</b></p>
        <p>Decision &nbsp; <b>{escape(sample['state'])}</b></p></section>"""
    marker = ''
    if sample and sample['edges']:
        marker = """<g transform="translate(-48 -147)"><circle r="4" fill="#175ecb" stroke="white" stroke-width="1.4"/>
        <path d="M0 0V-25H-20" stroke="#175ecb" fill="none" stroke-width="1.4"/>
        <rect x="-96" y="-35" width="78" height="20" fill="#175ecb" rx="4"/>
        <text x="-57" y="-22" style="fill:white;stroke:none;font-size:9px">Aragó · 274</text></g>"""
    stamp = datetime.fromisoformat(manifest['start']).astimezone(MADRID).strftime('%d %b %Y · %H:%M')
    scored = result['status']=='scored'
    legend = ('Teal · correct &nbsp; / &nbsp; Rust · errors &nbsp; / &nbsp; Grey · unscored'
              if scored else 'Blue · Aragó 274 &nbsp; / &nbsp; Teal · other candidate links')
    def percent(name):
        return f"{result[name]['agreement']:.1%}" if scored else 'Unscored'
    state = 'Holdout evaluated' if scored else 'Insufficient evidence'
    explanation = ('Both estimators use the same later observations.' if scored else
                   'A score requires reviewed links, aligned speeds, two training dates and a later test date.')
    status = counts['states']
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>URBANX · Traffic calibration</title>
    <style>
    *{{box-sizing:border-box}}body{{margin:0;background:#f5f5f1;color:#202d37;font:15px/1.45 Arial,sans-serif}}
    header,footer,.line,.stats{{display:flex;align-items:center;justify-content:space-between}}
    header{{padding:18px 4%;background:white;border-bottom:1px solid #ddd}}
    strong{{font-size:23px;letter-spacing:-1px}}em,small{{color:#175ecb;font-style:normal}}
    small,header span{{font-size:12px;letter-spacing:1.1px;font-weight:bold}}
    main{{padding:24px 4%}}h1,h2,p{{margin:0}}h1{{font-size:33px;letter-spacing:-1px}}h2{{font-size:21px;margin:7px 0}}
    p,footer{{color:#56646b}}p b{{color:#23343c}}mark{{padding:8px 14px;background:#fff0d7;color:#854407;border-radius:5px;font-weight:bold}}
    .stats,article,aside{{border:1px solid #dddeda;border-radius:12px;background:white;overflow:hidden}}
    .stats{{margin:20px 0;padding:17px 0}}.stats div{{padding:0 24px;width:25%;border-left:1px solid #e3e4e1}}
    .stats div:first-child{{border:0}}.stats b{{font-size:28px}}
    .grid{{display:grid;grid-template-columns:minmax(0,1fr) 355px;gap:18px}}
    article{{display:flex;flex-direction:column}}article .line{{padding:13px 18px}}article h2{{font-size:17px;margin:0}}
    svg{{width:100%;flex:1;height:430px;background:#f1eee5}}text{{font:600 8px Arial;paint-order:stroke;stroke:white;stroke-width:2.3;fill:#53606a;text-anchor:middle}}
    section{{padding:18px 22px}}section+section{{border-top:1px solid #e4e4df}}section p{{margin-top:6px;font-size:14px}}
    section .line{{margin-top:10px}}footer{{font-size:13px;margin-top:16px}}
    @media(max-width:880px){{.grid{{grid-template-columns:1fr}}.stats{{flex-wrap:wrap}}.stats div{{width:50%}}.line,footer{{flex-wrap:wrap}}}}
    </style><header><strong>URBAN<em>X</em></strong><span>BARCELONA &nbsp; / &nbsp; EIXAMPLE</span>Traffic calibration &nbsp; · &nbsp; 23</header>
    <main><div class="line"><div><h1>Traffic calibration review</h1>
    <p>Municipal states · {stamp} Madrid &nbsp; / &nbsp; SUMO pilot · Synthetic</p></div><mark>{state}</mark></div>
    <div class="stats"><div><b>{counts['snapshot_ids']}</b><p>Citywide segment IDs</p></div>
    <div><b>{counts['linked']} / {counts['window_sections']}</b><p>Sections with candidate links</p></div>
    <div><b>{counts['linked_edges']}</b><p>Directed edges linked</p></div>
    <div><b>{result['model']['n']}</b><p>Scored holdout samples</p></div></div>
    <div class="grid"><article><div class="line"><h2>Directed network · pilot detail</h2><p>North up &nbsp; ↑</p></div>
    <svg viewBox="-315 -275 560 310" preserveAspectRatio="xMidYMid slice" role="img" aria-label="Mapped edges in local metres">
    <path d="{blocks}" stroke="#c9c6bb" stroke-width=".5" fill="#e1ddd3"/>
    <g stroke="#fff" fill="none" stroke-linecap="round">{streets}</g><g fill="#adbf9e">{trees}</g>
    <g fill="none">{''.join(layers)}</g>{labels}
    {marker}</svg>
    <div class="line"><p>{legend}</p></div></article><aside>
    <section><small>MATCH REVIEW</small>
    <div class="line">Unmatched <b>{status.get('unmatched',0)}</b></div>
    <div class="line">Low confidence <b>{status.get('low_confidence',0)}</b></div>
    <div class="line">Ambiguous <b>{status.get('ambiguous',0)}</b></div>
    <div class="line">Observation dates <b>{counts['observation_days']}</b></div></section>
    {focus}<section><small>HELD-OUT AGREEMENT</small>
    <div class="line">Speed categories <b>{percent('model')}</b></div>
    <div class="line">Time of day <b>{percent('baseline')}</b></div><p>{explanation}</p></section></aside></div>
    <footer><span>Inventory archive · {manifest['archive_date']} &nbsp; / &nbsp; {counts['snapshot_only']} state IDs absent from archive</span>
    <span>© OpenStreetMap contributors · ODbL &nbsp; / &nbsp; Ajuntament de Barcelona</span></footer></main></html>"""
