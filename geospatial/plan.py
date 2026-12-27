"""Review-only envelopes and itinerary. Never use these as runtime road geometry."""
import json
import math
from geospatial.network import blocks, walk
from geospatial.integrity import ROOT, verify

# Line numbers increase northeast along Consell and northwest along Girona.
COLUMNS = ["Roger de Llúria", "Bruc", "Girona", "Bailèn"]
ROWS = ["Diputació", "Consell de Cent", "Aragó", "València"]


def build():
    verify()
    data = json.loads((ROOT / "inputs/review.json").read_text(encoding="utf8"))
    lon, lat = data["junction"]
    osm = json.loads((ROOT / "inputs/streets.json").read_text(encoding="utf8"))
    nodes = osm["nodes"]
    if nodes["11142084213"][0] != data["junction"]:
        raise ValueError("Review changed junction")
    # Local linearization of WGS84 for this scouting diagram only.
    w = 1 - 0.00669437999 * math.sin(math.radians(lat)) ** 2
    dx = math.pi / 180 * 6378137 * math.cos(math.radians(lat)) / math.sqrt(w)
    dy = math.pi / 180 * 6335439.327 / w**1.5

    def metres(n):
        x, y = nodes[n][0]
        return (x-lon)*dx, (y-lat)*dy

    def screen(p):
        return (504 + (p[0]-lon)*dx*0.88, 485 - (p[1]-lat)*dy*0.88)

    def xy(p):
        x, y = screen(p)
        return f"{x:.2f},{y:.2f}"

    features = []
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1240" height="920" viewBox="0 0 1240 920">',
           '<rect width="1240" height="920" fill="#f7f4ec"/>',
           '<g font-family="DejaVu Sans" fill="#17363b">']

    def label(x, y, value, size=15, extra=""):
        svg.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" {extra}>{value}</text>')

    def feature(key, kind, coords, **props):
        features.append(dict(type="Feature", id=key, geometry=dict(type=kind, coordinates=coords),
                             properties=dict(name=key, runtime_approved=False, **props)))

    label(36, 44, "URBANX    /    EIXAMPLE", 26, 'font-weight="bold"')
    label(36, 73, f'Girona × Consell de Cent     •     {data["date"]}     /     OSM snapshot', 16)
    box = [[2.1650,41.3913],[2.1750,41.3913],[2.1750,41.3987],[2.1650,41.3987],[2.1650,41.3913]]
    feature("routing", "Polygon", [box], status="authored search boundary")
    outline = " ".join(map(xy, box))
    svg.append(f'<defs><clipPath id="area"><polygon points="{outline}"/></clipPath></defs>')
    svg.append(f'<polygon points="{outline}" fill="#e5ece7" stroke="#356971" stroke-width="2" stroke-dasharray="9 5"/>')
    cells = list(blocks(osm, COLUMNS, ROWS, metres))
    for i, ring in enumerate(cells):
        feature(f"B{i+1}", "Polygon", [ring], status="inferred from shared street nodes",
                sides=[COLUMNS[i%3], COLUMNS[i%3+1], ROWS[i//3], ROWS[i//3+1]])
        svg.append(f'<polygon points="{" ".join(map(xy, ring))}" fill="#abd5c7" stroke="white" stroke-width="3"/>')
    svg.append('<g clip-path="url(#area)" fill="none" stroke="#54847f" stroke-opacity=".35">')
    for tags, refs, _ in osm["ways"].values():
        if tags["highway"] not in {"footway", "path","cycleway"}:
            svg.append(f'<polyline points="{" ".join(xy(nodes[n][0]) for n in refs)}"/>')
    svg.append('</g>')
    for i, ring in enumerate(cells):
        x, y = [sum(axis)/4 for axis in zip(*(screen(p) for p in ring[:-1]))]
        label(x-11, y+6, f"B{i+1}", 15, 'font-weight="bold"')
    for i, n in enumerate(data["gate_nodes"]):
        point = nodes[n][0]
        feature(f"G{i+1}", "Point", point, osm_node=n, status="candidate routing gate")
        x, y = screen(point)
        svg.append(f'<rect x="{x-4}" y="{y-4}" width="8" height="8" fill="#17363b"/>')
        label(x+7,y-6,f"G{i+1}",13)
    for axis, names in enumerate((COLUMNS, ROWS)):
        for i, name in enumerate(names):
            if axis:
                a, b = (cells[0][0],cells[2][1]) if not i else (cells[3*i-3][3],cells[3*i-1][2])
            else:
                a, b = (cells[0][0],cells[6][3]) if not i else (cells[i-1][1],cells[i+5][2])
            x, y = screen(a)
            svg.append(f'<polyline points="{xy(a)} {xy(b)}" stroke="#356971" fill="none"/>')
            label(x, y-5, name, 14, f'transform="rotate({45 if not axis else -45} {x:.1f} {y:.1f})" '
                  + ('dx="8"' if not axis else 'text-anchor="end" dx="-26"'))
    route, ways = walk(osm, metres)
    feature("walk", "LineString", route, status="proposed", nominal_m=300, mode="foot", way_ids=ways)
    svg.append(f'<polyline points="{" ".join(map(xy, route))}" fill="none" stroke="#b94122" stroke-width="5"/>')
    for p, name in zip((route[0], data["junction"], route[-1]), ("A", "J", "B")):
        x, y = screen(p)
        svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="#b94122"/>')
        label(x+9, y+5, name, 15, 'font-weight="bold"')
    feature("junction", "Point", [lon,lat], status=data["classification"], through_traffic=False)
    for h in data["checkpoints"]:
        p = h["lonLat"]
        feature(h["id"], "Point", p, landmark=h["name"], status=h["role"], source=h["url"])
    info = json.loads((ROOT / "inputs/orthophoto.json").read_text(encoding="utf8"))
    for point in info["points"]:
        p = point["lonLat"]
        feature(point["id"], "Point", p, target=point["target"], status="held out, ICGC 2025")
        x, y = screen(p)
        svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="#48469b" stroke="white"/>')
    svg.append('<path d="M815 141l-8 32 8-6 8 6z M665 885h176v4H665z"/>')
    label(809, 133, "N")
    label(665, 878, "0", 13)
    label(799, 878, "200 m", 13)
    svg.append('<rect x="862" width="378" height="920" fill="#17363b"/><g fill="#f7f4ec">')
    for y, title, lines in [
        (65, "01    /    SURVEY LIMITS", ["9 mint cells • street to street", "Dashed line • routing search area",
          "Purple dots • 10 image checks", "G1–G6 • candidate network links"]),
        (275, "02    /    WALK   300 m", ["A   Start near Bruc", "J    Turn at Girona after 150 m",
          "B   End beyond Aragó", "Check crossings before use."]),
        (485, "03    /    EVIDENCE", ["July 2022    Green axes plan", "July 2023    Square documented",
          "2013–24      Photo references", "No through traffic at J."]),
        (695, "04    /    REVIEW ONLY", ["Verify every edge against survey.", "No control accuracy established.",
          "Do not import into UE or SUMO."])]:
        label(890, y, title, 19, 'font-weight="bold" fill="#abdccc"')
        for i, line in enumerate(lines):
            label(890, y+42+29*i, line, 16)
    label(36, 885, "© OpenStreetMap contributors • ODbL 1.0   /   Image points © ICGC 2025 • CC BY 4.0", 13)
    svg.append("</g></g></svg>")
    return {"pilot.geojson": json.dumps(dict(type="FeatureCollection", features=features),
                                        indent=2, ensure_ascii=False)+"\n",
            "pilot.svg": "\n".join(svg)+"\n"}


if __name__ == "__main__":
    for filename, content in build().items():
        (ROOT / filename).write_text(content, encoding="utf8", newline="\n")
