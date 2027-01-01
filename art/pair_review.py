"""Compare the two synthetic plaza trials at the same simulation tick."""
import csv
from math import hypot
from pathlib import Path
import sys


def load(path):
    tracks = {3: [], 4: []}
    with open(path, newline='') as f:
        for row in csv.DictReader(f):
            p = {key: float(value) for key, value in row.items()}
            track = tracks[p['id']]
            if p['tick'] != len(track):
                raise ValueError('Expected consecutive 20 Hz positions')
            track.append(p)
    if any(len(track) < 241 for track in tracks.values()):
        raise ValueError('Incomplete plaza trial')
    return tracks


def panel(tracks, title, caption):
    tick = 174
    first = tracks[3][tick]
    ox, oy = first['player_east'] + 1810, -first['player_north'] - 350
    trails, markers = '', ''
    for track, color in zip(tracks.values(), ('#06786f', '#385bb0')):
        for end, style in [(220, 'stroke-dasharray="5 6" opacity=".38"'), (tick, '')]:
            pts = ' '.join(f"{p['east']+1810},{-p['north']-350}" for p in track[80:end+1])
            trails += f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="4" {style}/>'
        p = track[tick]
        markers += f"""<g transform="translate({p['east']+1810} {-p['north']-350}) rotate({p['yaw']})">
        <circle r="18" fill="{color}" stroke="white" stroke-width="2"/>
        <path d="M0 -11L8 8L0 4L-8 8Z" fill="white"/></g>"""
    return f"""<section><h2>{title}</h2><svg viewBox="0 0 440 345">
    <circle cx="{ox}" cy="{oy}" r="75" stroke="#b78327" fill="#ffedc8" stroke-dasharray="6 5"/>
    {trails}<circle cx="{ox}" cy="{oy}" r="19" fill="#d37a1e"/>{markers}
    <path d="M28 307h100m-100 -5v10m100 -10v10" stroke="#486364" stroke-width="1.5"/>
    <text x="64" y="331" font-size="14" fill="#486364">1 m</text></svg>
    <p>{caption}</p></section>"""


def render(pair, late):
    simultaneous = sum(a['north'] < -550 and b['north'] > -450
                       for a, b in zip(pair[3], pair[4]))
    gap = min(hypot(p['east']-p['player_east'], p['north']-p['player_north'])
              for tracks in (pair, late) for track in tracks.values() for p in track)
    waiting = [p for p in late[4] if p['travel'] == late[4][174]['travel']]
    return f"""<!doctype html><meta charset="utf-8"><title>URBANX · Walking companions</title>
    <style>body{{background:#102d37;color:#f9f8ef;font:17px Arial,sans-serif;margin:32px 40px}}
    header,main,footer{{display:flex;justify-content:space-between}}
    header{{color:#91e4d2;font-size:14px;letter-spacing:2px}}h1{{font-size:32px;margin:15px 0 22px}}
    section{{width:49%;border-radius:12px;background:#f7f6ed;color:#143b43;overflow:hidden}}
    h2{{font-size:21px;margin:21px 24px 0}}svg{{width:100%;display:block}}
    p{{margin:10px 24px 22px;line-height:1.45}}footer{{margin:24px 0 16px}}
    small{{color:#c5dfdf;font-size:15px}}</style>
    <header>URBANX / PLAZA · SYNTHETIC PAIR <span>OFFLINE C++ TRACE · 8.70 s</span></header>
    <h1>How two walkers pass a stationary player</h1>
    <main>{panel(pair,'Both paths blocked',f'The walkers pass on opposite sides. Their detours overlap for {simultaneous/20:.2f} seconds.')}
    {panel(late,'One path blocked',f'The blue walker waits {(len(waiting)-1)/20:.2f} seconds while the green walker takes a longer path.')}</main>
    <footer><span style="color:#7aead5">● Walker 3</span><span style="color:#9bbcff">● Walker 4</span>
    <span style="color:#ffbf67">● Player</span><span>Closest to player <b>{gap:.1f} cm</b></span></footer>
    <small>Arrows show facing direction. Dashed lines show the remaining path. The circle marks 75 cm from the player.</small>"""


if __name__ == '__main__':
    Path(sys.argv[3]).write_text(render(load(sys.argv[1]), load(sys.argv[2])), encoding='utf8')
