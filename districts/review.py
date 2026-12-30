"""Static evidence from the same geometries used by the seam probe."""
def render(output, extent, context, tiles, points, stats):
    left,bottom,right,top = extent.bounds
    def path(coords):
        return 'M'+' '.join(f'{x:.2f},{-y:.2f}' for x,y in coords)
    svg = [f'<svg viewBox="{left} {-top} {right-left} {top-bottom}" width="828">']
    for poly in context["buildings"]:
        if poly.geom_type == "Polygon":
            rings = ''.join(path(r.coords)+'Z' for r in [poly.exterior,*poly.interiors])
            svg.append(f'<path d="{rings}" fill-rule="evenodd" fill="#c7d1cb"/>')
    for line in context["links"]:
        if line.geom_type == "LineString":
            svg.append(f'<path d="{path(line.coords)}" fill="none" stroke="#95a8ac" stroke-width=".55"/>')
    for tree in context["trees"]:
        if tree.geom_type == "Point":
            svg.append(f'<circle cx="{tree.x}" cy="{-tree.y}" r="1.3" fill="#639982"/>')
    for i,tile in enumerate(tiles.values()):
        colour = "#2679db" if i == 0 else "#008071"
        svg.append(f'<path d="{path(tile.exterior.coords)}" fill="{colour}" fill-opacity=".16" stroke="{colour}" stroke-width=".7"/>')
    for colour,width in [("white",6),("#bb3619",3)]:
        svg.append(f'<path d="{path(points)}" stroke="{colour}" stroke-width="{width}" fill="none" stroke-linejoin="round"/>')
    for (x,y),label,offset in [(points[0],"Eixample", -61),(points[-1],"Passeig de Gràcia",10)]:
        svg.append(f'<circle cx="{x}" cy="{-y}" r="5" fill="#bb3619" stroke="white" stroke-width="2"/>')
        svg.append(f'<rect x="{x-15}" y="{-y+offset}" width="{len(label)*5.6+16}" height="21" rx="3" fill="#142f39"/>')
        svg.append(f'<text x="{x-9}" y="{-y+offset+14}" fill="white" font-size="10">{label}</text>')
    svg.append('</svg>')
    html = f"""<!doctype html><meta charset="utf-8"><title>URBANX • Corridor review</title>
<style>
body{{background:#102c36;color:#f5f6ee;font:16px Arial,sans-serif;margin:36px}}
header,footer,main{{display:flex;justify-content:space-between;align-items:center}}
header,b{{letter-spacing:2px;font-size:14px;color:#86ddc7}}
h1{{font-size:38px;letter-spacing:-1px;margin:18px 0 24px}}
main{{background:#193b45;border-radius:12px;overflow:hidden}}
svg{{background:#f4f3ea}}aside{{width:245px;padding:26px}}
h2{{font-size:36px;margin:24px 0 4px}}p,footer{{line-height:1.5;color:#c0d3d6}}
hr{{margin:24px 0;border:0;border-top:1px solid #53727a}}footer{{font-size:13px;margin-top:18px}}
</style>
<header>URBANX &nbsp; / &nbsp; BARCELONA &nbsp; + &nbsp; 30 <span>OFFLINE GIS REVIEW &nbsp; · &nbsp; UE HOLD</span></header>
<h1>Eixample to Passeig de Gràcia</h1>
<main>{''.join(svg)}<aside><b>FOOTWAY TRACE</b>
<h2>{stats['metres']:.2f} m</h2>one way · {len(points)} mapped nodes
<h2>{len(tiles)} cells</h2>64 m square · grid north up
<h2>{2*(len(stats['cells'])-1)} crossings</h2>out and back
<hr><b>READING THE MAP</b><p>Blue marks the pilot cell. Green shows the review cells. The red line follows mapped footways.</p>
<p>Terrain, collision and live streaming await UE checks.</p></aside></main>
<footer><span>© OpenStreetMap contributors · ODbL · openstreetmap.org/copyright</span>ETRS89 / UTM 31N &nbsp; · &nbsp; Horizontal distances</footer>"""
    (output/"index.html").write_text(html,encoding="utf8")
