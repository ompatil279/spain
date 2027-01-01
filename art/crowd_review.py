"""Plot the two family tracks from the C++ simulation probe in local centimetres."""
import csv
from math import hypot
from pathlib import Path
import sys


def review(rows):
    tracks = {i: {int(r['tick']): r for r in rows if r['id'] == i} for i in (3, 4)}
    for track in tracks.values():
        if sorted(track) != list(range(40, 341)):
            raise ValueError("Expected both family tracks at 20 Hz")
    first, second = tracks.values()
    peer = min(hypot(a['east']-second[t]['east'], a['north']-second[t]['north'])
               for t, a in first.items())
    gap = min(hypot(p['east']+2180, p['north']-540)
              for track in tracks.values() for p in track.values() if p['player'])
    colors = ['#087970', '#4361b0']

    def point(row):
        return -row['east']-1830, 860-row['north']

    def panel(t, heading):
        art = ''
        markers = ''
        if first[t]['player']:
            art += '<circle cx="350" cy="320" r="75" stroke="#bf751c" stroke-dasharray="6 5" fill="#f7e7cd"/><circle cx="350" cy="320" r="24" fill="#dd8321"/>'
        for track, color in zip(tracks.values(), colors):
            for end, stroke, style in [(340, '#c7ceca', 'stroke-dasharray="6 7"'), (t, color, '')]:
                pts = ' '.join('%g,%g' % point(track[i]) for i in range(100, end+1))
                art += f'<polyline points="{pts}" stroke="{stroke}" stroke-width="5" fill="none" {style}/>'
            x, y = point(track[t])
            markers += f'<circle cx="{x}" cy="{y}" r="24" fill="{color}" stroke="white" stroke-width="3"/>'
        return f"""<section><h2>{heading}<small>{t/20:.1f} s</small></h2>
        <svg viewBox="0 0 550 565">{art}{markers}<path d="M38 509h100m-100 -6v12m100 -12v12" stroke="#425863" stroke-width="3"/>
        <text x="68" y="540" font-size="23" fill="#425863">1 m</text></svg></section>"""

    return f"""<!doctype html><meta charset="utf-8"><title>URBANX • Plaza spacing</title>
    <style>body{{background:#102d37;color:#faf9ef;font:18px Arial,sans-serif;margin:34px 42px}}
    header,main,footer,h2{{display:flex;align-items:center;justify-content:space-between}}
    header{{color:#91e4d2;font-size:15px;letter-spacing:2px}}h1{{font-size:34px;margin:14px 0 22px}}
    section{{width:32%;background:#f7f5ec;color:#163b44;border-radius:12px;overflow:hidden}}
    h2{{font-size:21px;margin:20px}}small{{font-size:16px;color:#466065}}svg{{width:100%;display:block}}
    footer{{margin-top:24px;font-size:17px}}p{{font-size:16px;color:#bfd6d6;line-height:1.5}}</style>
    <header>URBANX / PEDESTRIAN PLAZA <span>OFFLINE C++ TEST · 20 Hz</span></header>
    <h1>Two walkers yield to the player</h1>
    <main>{panel(128,'Approach')}{panel(240,'Both waiting')}{panel(324,'Moving again')}</main>
    <footer><span style="color:#6fe7d7">● Lead walker</span><span style="color:#9bb8ff">● Following walker</span>
    <span style="color:#ffc668">● Player</span><span>Closest to player <b>{gap:.1f} cm</b></span>
    <span>Closest pair <b>{peer:.1f} cm</b></span></footer>
    <p>The player leaves after 12 seconds. The dashed circle marks 75 cm. Distances are measured between centres.</p>"""


if __name__ == '__main__':
    with open(sys.argv[1], newline='') as f:
        samples = [{k: float(v) for k, v in row.items()} for row in csv.DictReader(f)]
    Path(sys.argv[2]).write_text(review(samples), encoding='utf8')
