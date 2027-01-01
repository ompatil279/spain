"""Draw the measured café approach from the persistent-player C++ probe."""
import csv
from math import hypot
from pathlib import Path
import sys


def review(rows):
    path = [r for r in rows if r['id'] == 6]
    if [r['tick'] for r in path] != list(range(341)) or not all(r['player'] for r in path):
        raise ValueError('Expected the full stationary player trace')
    gap = min(hypot(r['east'] + 1700, r['north'] + 900) for r in path)
    end = next(r for r in path if r['east'] == -2350 and r['north'] == -900)
    extra = end['travel'] - abs(end['east'] - path[0]['east'])
    marks = []
    for t, label in [(100, 'Waiting'), (150, 'Passing'), (210, 'Back on route')]:
        p = path[t]
        x, y = p['east'] + 2020, -p['north'] - 710
        sign = 1 if t == 150 else -1
        marks.append(f"""<path d="M{x} {y}v{sign*70}" stroke="#407675" stroke-width="1.5"/>
        <circle cx="{x}" cy="{y}" r="10" fill="#06796e" stroke="white" stroke-width="2"/>
        <text x="{x}" y="{y+sign*86+5}" font-weight="bold">{label}</text>
        <text x="{x}" y="{y+sign*106+5}" font-size="13">{t/20:.2f} s</text>""")
    points = ' '.join(f"{r['east']+2020},{-r['north']-710}" for r in path)
    return f"""<!doctype html><meta charset="utf-8"><title>URBANX • Plaza detour</title>
    <style>body{{background:#102d37;color:#faf9ef;font:17px Arial,sans-serif;margin:30px 40px}}
    header,footer{{display:flex;align-items:center;justify-content:space-between}}
    header{{color:#91e4d2;font-size:15px;letter-spacing:2px}}h1{{font-size:32px;margin:14px 0 20px}}
    svg{{width:100%;background:#f8f6ee;border-radius:14px;font-size:15px;fill:#143e42;text-anchor:middle}}
    footer{{margin-top:20px}}p{{color:#bdd4d6;font-size:15px}}</style>
    <header>URBANX / PLAZA · CAFÉ APPROACH <span>OFFLINE C++ TRACE · 20 Hz</span></header>
    <h1>The walker passes while the player stays in place</h1>
    <svg viewBox="0 0 650 410">
    <defs><pattern id="grid" width="25" height="25" patternUnits="userSpaceOnUse" x="20" y="15">
    <path d="M25 0H0V25" fill="none" stroke="#d6dfd8" stroke-width=".7"/></pattern>
    <clipPath id="view"><rect x="0" y="0" width="650" height="290"/></clipPath></defs>
    <rect width="650" height="290" fill="url(#grid)"/>
    <path d="M0 290H650" stroke="#8e9f99" stroke-dasharray="4 4"/>
    <circle cx="320" cy="190" r="75" fill="#fae8c6" stroke="#d4912b" stroke-dasharray="4 4"/>
    <path d="M0 190H650" stroke="#9fa8a4" stroke-dasharray="6 5" stroke-width="2"/>
    <polyline clip-path="url(#view)" points="{points}" stroke="#08796c" stroke-width="5" fill="none"/>
    <path d="M42 181L29 190L42 199M517 181L504 190L517 199" stroke="#08796c" stroke-width="5" fill="none"/>
    <circle cx="320" cy="190" r="16" fill="#d8851c"/><text x="320" y="229">Player</text>
    {''.join(marks)}
    <text x="54" y="169" font-size="13">To café</text>
    <path d="M490 361h100m-100 -5v10m100 -10v10" stroke="#456060" stroke-width="2"/>
    <text x="540" y="385" font-size="13">1 m</text></svg>
    <footer><span>Closest centres <b>{gap:.1f} cm</b></span><span>Extra walking <b>{extra/100:.2f} m</b></span>
    <span>Café arrival <b>{end['tick']/20:.2f} s</b></span></footer>
    <p>The grid shows 25 cm cells. The dashed circle marks 75 cm around the player. The view shows the detour section only.</p>"""


if __name__ == '__main__':
    with open(sys.argv[1], newline='') as f:
        data = [{k: float(v) for k, v in row.items()} for row in csv.DictReader(f)]
    Path(sys.argv[2]).write_text(review(data), encoding='utf8')
