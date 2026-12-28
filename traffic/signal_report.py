"""Validate pairing and produce the offline comparison from trace summaries."""
from collections import Counter
from itertools import product
from statistics import mean
from pathlib import Path
import json
import sys


def summary(data):
    rows = data["rows"]
    keys = ("fixed", "responsive", "ppo")
    expected = set(product(data["rates"], range(2511, 2516), (False, True), keys))
    hashes = {}
    table = []
    for r in rows:
        pair = r["load"], r["seed"]
        if hashes.setdefault(pair, r["demand_sha"]) != r["demand_sha"]:
            raise ValueError("unpaired demand")
        key = (*pair, r["outage"], r["policy"])
        if key not in expected or (r["outage"] and not r["fallback"]):
            raise ValueError("unexpected or missing fallback")
        expected.remove(key)
    if expected:
        raise ValueError("incomplete trial")
    for outage, policy in product((False, True), keys):
        arm = [r for r in rows if r["outage"] == outage and r["policy"] == policy]
        def avg(f):
            return round(mean(f(r) for r in arm), 2)
        table.append(dict(policy=policy, outage=outage,
                          completed=avg(lambda r: sum(r["completed"])),
                          unfinished=avg(lambda r: sum(r["unfinished"])),
                          queue=avg(lambda r: r["queue_p95"]),
                          walk=avg(lambda r: r["mean_wait"][2]),
                          gap=avg(lambda r: r["disparity_s"]),
                          worst=avg(lambda r: max(r["mean_wait"])),
                          groups=dict(Counter(r["worst"] for r in arm)),
                          maximum=max(max(r["max_wait"]) for r in arm),
                          failed=sum(bool(r["violations"]) for r in arm)))
    return table


def render(rows):
    html = """<!doctype html><meta charset=utf-8><title>URBANX · Signal trials</title>
<style>
body{background:#f5f4ee;color:#12363a;font:18px Arial;margin:42px auto;width:1080px}
header,section{display:flex;justify-content:space-between;align-items:center}
header{font:bold 16px monospace;letter-spacing:2px;border-bottom:2px solid;padding-bottom:20px}
mark{background:#ffdeb0;color:#753500;padding:8px}h1{font-size:44px;letter-spacing:-1.4px;margin-bottom:0}
p{line-height:1.5}h2{font-size:21px;margin:28px 0 8px}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
td,th{text-align:right;padding:11px 13px;border-bottom:1px solid #ccd4cb}
th{font-size:15px;background:#e2e9e3}td:first-child,th:first-child{text-align:left;width:155px}
td:last-child{font-weight:bold;color:#007461}tr.bad td:last-child{color:#b44220;background:#ffe4cf}
section{background:#12363a;color:white;padding:22px 24px;margin-top:30px}
small{display:block;line-height:1.45;margin-top:15px}
</style><header>URBANX &nbsp; / &nbsp; BARCELONA <mark>25 &nbsp; SYNTHETIC QUEUE TEST</mark></header>
<h1>Signal trials on Carrer d’Aragó</h1>
<p>Three demand profiles × five paired seeds × two sensor conditions × three policies · 600 seconds per trial</p>"""
    for outage, title in enumerate(("Normal sensing", "Sensor loss from 100 to 200 seconds")):
        html += f"<h2>{title}</h2><table><tr><th>Policy</th><th>Served</th><th>Unfinished</th><th>Queue p95</th><th>Walk wait (s)</th><th>Wait gap (s)</th><th>Failed runs</th></tr>"
        for r in rows:
            if r["outage"] != outage:
                continue
            label = {"fixed": "Fixed time", "responsive": "Responsive", "ppo": "PPO"}[r["policy"]]
            html += f'<tr class="{"bad" if r["failed"] else "ok"}"><td>{label}</td>'
            for field in ("completed", "unfinished", "queue", "walk", "gap"):
                html += f'<td>{r[field]:.2f}</td>'
            html += f'<td>{r["failed"]} / 15</td></tr>'
        html += "</table>"
    for key, label in (("ppo", "PPO"), ("fixed", "Fixed time"), ("responsive", "Responsive")):
        group = [r for r in rows if r["policy"] == key]
        if any(r["failed"] for r in group):
            peak = max(r["maximum"] for r in group)
            html += f"<section><strong>{label} rejected</strong>Longest queue wait &nbsp; {peak} s &nbsp; / &nbsp; Limit &nbsp; 100 s</section>"
    return html + """<small>Values are means across 15 runs except failure counts. Served includes pedestrian starts.
    Wait gap is the difference between the highest and lowest group mean delays.<br>
    Site geometry © OpenStreetMap contributors. Timings and arrivals are synthetic. No live signal connection.</small>"""


if __name__ == "__main__":
    rows = summary(json.loads(Path(sys.argv[1]).read_bytes()))
    Path(sys.argv[2]).write_text(render(rows), encoding="utf8")
