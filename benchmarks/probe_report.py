"""Render the published portable measurements separately from UE acceptance."""
import csv
from pathlib import Path
import sys


def render():
    with Path("docs/evidence/28-replay.csv").open() as f:
        rows = list(csv.reader(f))[1:]
    bands = [list(map(int, row[5:])) for row in rows]
    if len(rows) != 3 or len({tuple(b) for b in bands}) != 1 or sum(bands[0]) != 27175:
        raise ValueError("unexpected replay coverage")
    table = ""
    for run, decode, *times in rows:
        table += f"<tr><td>Run {int(run)}</td><td>{float(decode):.2f} ms</td>"
        table += "".join(f"<td>{int(n)} ns</td>" for n in times[:3]) + "</tr>"
    bins = "".join(f"<div>{label} m<strong>{count:,}</strong></div>"
                   for label, count in zip(("0–30","30–100","100–300","300–1,000","1,000+"), bands[0]))
    return f"""<!doctype html><meta charset=utf-8><title>URBANX · Replay benchmark</title>
<style>
body{{margin:40px auto;max-width:1050px;background:#f5f5ef;color:#123b3b;font:18px/1.5 Arial}}
header,section{{display:flex;align-items:center;justify-content:space-between;gap:14px}}
header{{font:bold 16px monospace;letter-spacing:2px;border-bottom:1px solid #849e98;padding-bottom:20px}}
mark{{background:#ffdfad;color:#753811;padding:9px}}
h1{{font-size:42px;letter-spacing:-1px;margin:28px 0 0}}p{{margin:5px 0 24px}}
table{{width:100%;border-collapse:collapse;background:white}}
td,th{{text-align:right;padding:12px 20px;border-bottom:1px solid #dee6df;font-variant-numeric:tabular-nums}}
th{{background:#123b3b;color:white}}td:first-child,th:first-child{{text-align:left}}
h2{{font-size:22px;margin:26px 0 12px}}
div{{background:#e4ebe4;flex:1;padding:16px;border-radius:7px}}
div:nth-child(3){{background:#006d5e;color:white}}strong{{font-size:26px;display:block}}
footer{{border-top:1px solid #b4c4ba;margin-top:22px;padding-top:14px}}
small{{display:block;margin-top:10px}}
</style><header>URBANX &nbsp; / &nbsp; BARCELONA <mark>28 · CPU REPLAY ONLY</mark></header>
<h1>Traffic replay benchmark</h1>
<p>AMD EPYC 7763 · Linux · GCC 14.2 · 2,803 recorded simulation frames per run</p>
<table><tr><th>After warm-up</th><th>Full decode</th><th>Sample p50</th><th>Sample p95</th><th>Sample p99</th></tr>
{table}</table><h2>Vehicle poses by distance from the pilot origin</h2>
<section>{bins}</section><small>All 27,175 poses per pass come from the same traffic clip. Other distances need separate coverage.</small>
<footer><b>Unreal Engine measurements pending</b><br>25 captures per build and resolution · Five presets · Three walks, wet night and extended traversal
<small>Sampling time excludes rendering, actor placement and disk reads. Gameplay FPS remains unmeasured.</small></footer>"""


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(render(), encoding="utf8")
