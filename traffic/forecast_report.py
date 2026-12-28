"""Render Step 24 synthetic diagnostics alongside the separate observed audit."""
import json
import sys
from pathlib import Path


def report(root):
    data = json.loads((root/"24-summary.json").read_bytes())
    coverage = json.loads((root/"24-coverage.json").read_bytes())["counts"]
    if data["meta"]["source"] != "synthetic-v1":
        raise ValueError("this report is for the synthetic v1 fixture")
    rows = [r for r in data["results"] if r["period"] == "locked"]
    checks = data["review"]
    html = """<!DOCTYPE html><meta charset="utf-8"><title>URBANX · Forecast review</title>
<style>
body{margin:0 auto;max-width:1080px;padding:42px 56px;background:#f5f4ee;color:#142e33;font:18px Arial}
header,section,article{display:flex;justify-content:space-between;align-items:center}
header{font:bold 15px monospace;letter-spacing:2px;border-bottom:2px solid;padding-bottom:18px}
h1{font-size:46px;letter-spacing:-1.7px;margin:34px 0 8px}p{line-height:1.5;margin:8px 0 24px}
mark{background:#ffddae;color:#753611;padding:8px 13px;font:bold 14px monospace}
section{margin:20px 0}aside{width:160px}strong{font-size:26px}small{display:block;margin:7px 0}
main{flex:1;border-left:1px solid #b3bfbb;background:repeating-linear-gradient(90deg,transparent 0 calc(20% - 1px),#dadfd9 calc(20% - 1px) 20%)}
div{height:23px;margin:6px 0;background:#607880;position:relative}
div+div{background:#007d71}div+div+div{background:#cc6539}
b{position:absolute;left:100%;padding:2px 9px;font:16px monospace}
span{padding-right:28px;font-weight:bold}footer{border-top:1px solid #9aa;margin-top:28px;padding-top:12px}
article{background:#12363a;color:white;padding:20px 25px;margin-top:30px}
</style><header>URBANX &nbsp; / &nbsp; BARCELONA <mark>24 &nbsp; SYNTHETIC TEST</mark></header>
<h1>Traffic forecast comparison</h1>
<p>Final 24 hours · Macro F1 across five congestion classes · Scale from 0 to 1, higher is better</p>
<span style="color:#526970">■ Persistence</span><span style="color:#007266">■ Previous week</span>
<span style="color:#b74e25">■ Boosted trees with fallback</span>"""
    for r in rows:
        scores = r["overall"]
        html += f'<section><aside><strong>{r["minutes"]} min</strong><small>{scores["n"]} forecasts</small></aside><main>'
        for key in ("persistence", "seasonal", "candidate"):
            html += f'<div style="width:{100*scores[key]}%"><b>{scores[key]:.4f}</b></div>'
        html += "</main></section>"
    html += f"""<article><strong>Isolation Forest</strong>
    {checks['tp']} correct alerts &nbsp; / &nbsp; {checks['fp']} false alarms &nbsp; / &nbsp; {checks['fn']} missed
    &nbsp; · &nbsp; All three periods</article>
    <footer><p><b style="position:static;padding:0;font:bold 18px Arial">Barcelona data remains unscored.</b>
    The municipal feed supplied {coverage['observation_slots']} five-minute bins.
    The audit found {coverage['states'].get('reviewed', 0)} approved segment mappings.</p></footer>"""
    return html


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(report(Path("docs/evidence")), encoding="utf8")
