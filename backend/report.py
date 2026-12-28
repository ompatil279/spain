"""Read-only HTML run sheet. Values come from persisted, completed paired runs."""
from statistics import mean
from html import escape


def sheet(dataset, pairs):
    times = [d['median_time_s'] for _,_,d in pairs]
    queues = [d['queue_p95_m'] for _,_,d in pairs]
    completed = sum(x['completed'] for a,b,_ in pairs for x in (a,b))
    requested = sum(x['requested'] for a,b,_ in pairs for x in (a,b))
    rows = []
    for a, b, delta in pairs:
        bars = ''.join(f'<i style="width:{100*v/peak:.2f}%"></i>'
                       for peak in [max(1,max(x["queue_p95_m"] for u,w,_ in pairs for x in (u,w)))]
                       for v in (a['queue_p95_m'],b['queue_p95_m']))
        rows.append(f"""<tr><td>{a['seed']}</td><td>{a['median_time_s']:.3f}</td>
          <td>{b['median_time_s']:.3f}</td><td>{delta['median_time_s']:+.3f} s</td>
          <td><div>{bars}</div></td><td>{delta['queue_p95_m']:+.3f} m</td></tr>""")
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
    <title>URBANX · Paired run sheet</title>
    <style>
    *{{box-sizing:border-box}}body{{margin:0;color:#142d38;background:#f5f6f2;font:17px Arial,sans-serif}}
    header,footer,section,aside{{display:flex;align-items:center;justify-content:space-between}}
    header{{background:#102e39;color:#fff;padding:24px 5%;letter-spacing:2px;font-size:14px}}
    b{{font-size:24px;letter-spacing:3px}} b span{{color:#7fdfcb}} main{{margin:36px 5%}}
    h1{{font-size:43px;letter-spacing:-1.6px;margin:10px 0}}p{{color:#4b6269;margin:0}}
    small,th{{font-size:13px;letter-spacing:1.2px;text-transform:uppercase;font-weight:bold}}
    small{{color:#0a7069}}section{{margin:32px 0;padding:22px 0;border-block:1px solid #b8c8c6}}
    article{{width:33%;padding-left:32px;border-left:1px solid #cad6d4}}
    article:first-child{{padding:0;border:0}}strong{{display:block;font: bold 36px Arial;margin-top:8px}}
    aside{{margin-bottom:14px}}aside span{{font-size:14px}}em{{display:inline-block;width:22px;height:7px;margin:0 8px 1px 20px}}
    table{{border-collapse:collapse;width:100%;text-align:right;font:17px monospace}}
    th,td{{padding:14px 18px;border-bottom:1px solid #d8e1df}}th{{background:#e3ebe8;font: bold 13px Arial;letter-spacing:.7px}}
    th:first-child,td:first-child{{text-align:left}}td:nth-child(4),td:last-child{{color:#904108;font-weight:bold}}
    td:nth-child(5){{width:32%}}th:nth-child(5){{text-align:left}}
    i,em:first-child{{background:#167a71}}i{{display:block;height:7px;border-radius:1px}}
    i+i,em:last-child{{background:#d57534}}i+i{{margin-top:4px}}
    footer{{margin-top:23px;color:#47636a;font:14px monospace}}a{{color:inherit}}
    </style>
    <header><b>URBAN<span>X</span></b> <span>BARCELONA &nbsp; / &nbsp; EIXAMPLE</span>CONTROL SERVICE &nbsp; · &nbsp; API v1</header>
    <main><small>Experiment 16 &nbsp; / &nbsp; synthetic traffic</small>
    <h1>Aragó × Girona lane restriction</h1>
    <p>One lane closed after 5 s &nbsp; · &nbsp; 60 s measurement window &nbsp; · &nbsp; Matched evening demand</p>
    <section><article><small>Trips completed</small><strong>{completed} / {requested}</strong></article>
    <article><small>Mean change in median trip time</small><strong>{mean(times):+.2f} s</strong></article>
    <article><small>Mean change in p95 queue</small><strong>{mean(queues):+.3f} m</strong></article></section>
    <aside><small>{len(pairs)} matched pairs &nbsp; / &nbsp; {len(pairs)*2} completed runs</small>
    <span><em></em>Baseline <em></em>Lane closed</span></aside>
    <table><thead><tr><th>Seed</th><th>Baseline (s)</th><th>Closed (s)</th><th>Median Δ</th>
    <th>Queue length · p95</th><th>Queue Δ</th></tr></thead><tbody>{''.join(rows)}</tbody></table>
    <footer><span>Dataset &nbsp; {escape(str(dataset))}</span>SUMO &nbsp; / &nbsp; Simulation only · No field observations</footer>
    </main></html>"""
