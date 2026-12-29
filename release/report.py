"""Browser review for the fixed Step 29 audit, never a live release approval."""
import json
from pathlib import Path
import sys


def report():
    result = json.loads(Path("docs/evidence/29-regression.json").read_bytes())
    checks = [
        ("Map alignment", "OPEN", f"Ten image offsets, median {result['image_median_m']} m. Independent ground survey missing."),
        ("Visual match", "OPEN", "Six matched UE5 camera views still required."),
        ("Motion", "OPEN", "Protected replay reproduced. Ten-minute two-junction video missing."),
        ("Performance", "OPEN", "No packaged 1080p frame traces on named Windows hardware."),
        ("Calibration", "OPEN", "No approved street links or independent holdout period."),
        ("Scenario robustness", "PASS", f"{result['pairs']} paired seeds reproduced. All 120 trips finished in each arm."),
        ("Distribution", "OPEN", "Source screening passed. Cooked assets and in-game credits await review.")
    ]
    rows = "".join(f'<tr><th>{name}</th><td class="{status}">{status}</td><td>{note}</td></tr>'
                   for name, status, note in checks)
    return f"""<!doctype html><meta charset="utf-8"><title>URBANX · Release review</title>
<style>
body{{max-width:1100px;margin:36px auto;background:#f5f5ef;color:#123b3b;font:18px/1.5 Arial}}
header,section{{display:flex;align-items:center;justify-content:space-between;gap:18px}}
header{{font:bold 16px monospace;letter-spacing:2px;border-bottom:1px solid #a3b9b3;padding-bottom:18px}}
mark{{background:#ffddab;color:#703e10;padding:8px}}
h1{{font-size:40px;letter-spacing:-1px;margin:24px 0 12px}}
article{{background:#153f40;color:white;flex:1;padding:16px 22px;border-radius:8px}}
b{{color:#ffd69d;float:right}}small{{display:block;margin-top:6px}}
table{{margin:24px 0 18px;width:100%;border-collapse:collapse;background:white}}
td,th{{border-bottom:1px solid #d5ded6;text-align:left;padding:13px}}
th{{width:215px}}.OPEN,.PASS{{font:bold 15px monospace;color:#995315}}.PASS{{color:#006247}}
footer{{color:#385d56;font-size:16px}}
</style><header>URBANX &nbsp; / &nbsp; BARCELONA <mark>29 · INTERNAL REVIEW</mark></header>
<h1>Eixample release audit</h1><section>
<article>v1.0 · Playable district<b>HOLD</b><small>Windows build and street-level acceptance pending</small></article>
<article>v1.5 · AI features<b>HOLD</b><small>Forecast validation pending · Learned signal policy rejected</small></article>
</section><table>{rows}</table>
<footer>Source revision 64fa49c · {result['counts']['links']} GIS links · {result['protected_chunks']} matching protected replay chunks · {result['signal_runs']} synthetic signal trials<br>
This review covers the Eixample pilot only. No live Barcelona traffic or weather claims.</footer>"""


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(report(), encoding="utf8")
