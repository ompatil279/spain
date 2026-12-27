"""North-up review map. Each SVG group can be inspected in a layer editor."""
from shapely import get_parts
from simulation.frame import FRAME

COLOURS = {"medium":"#357a77","low":"#80ada6","unavailable":"#d4cdc1"}


def render(features, targets):
    def xy(p):
        return round(65+(p[0]-430180)*1.15,2),round(1040-(p[1]-4582510)*1.15,2)

    def path(coords):
        return "M"+" ".join("%g,%g"%xy(p) for p in coords)

    svg = ['<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="1490" height="1160">',
           '<rect width="1490" height="1160" fill="#faf8f2"/>',
           '<g font-family="DejaVu Sans" fill="#163641">']
    def text(x,y,value,size=17,colour="#163641"):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{colour}">{value}</text>')

    text(65,44,"URBANX    /    BARCELONA    •    EIXAMPLE",27)
    for layer in ["buildings","links","trees","controls","bounds","targets"]:
        svg.append(f'<g id="{layer}" inkscape:groupmode="layer" inkscape:label="{layer}">')
        for key,row in sorted(features.items()):
            if row["layer"]!=layer:
                continue
            for geom in get_parts(row["geometry"]):
                if layer=="buildings":
                    colour = COLOURS[row["height"]["confidence"]]
                    d = "".join(path(r.coords)+"Z" for r in [geom.exterior,*geom.interiors])
                    svg.append(f'<path d="{d}" fill-rule="evenodd" stroke="#faf8f2" stroke-width=".5" fill="{colour}"/>')
                elif layer=="bounds":
                    svg.append(f'<path d="{path(geom.exterior.coords)}" fill="none" stroke="#18384b" stroke-width="1.6" stroke-dasharray="6 5"/>')
                elif layer=="links":
                    svg.append(f'<path d="{path(geom.coords)}" fill="none" stroke="#7a7973" stroke-width=".85"/>')
                else:
                    x,y = xy(geom.coords[0])
                    fill = "#719336" if layer=="trees" else "#60616d"
                    svg.append(f'<circle cx="{x}" cy="{y}" r="{2 if layer=="trees" else 1.25}" fill="{fill}"/>')
        if layer=="targets":
            for t in targets:
                x,y=xy(t["EN_m"])
                svg.append(f'<circle cx="{x}" cy="{y}" r="6" fill="#d85121" stroke="white"/>')
                text(x-38 if t["id"]=="P02" else x+9,y-5,t["id"],14)
            x,y=xy(FRAME["origin_en_m"])
            svg.append(f'<circle cx="{x}" cy="{y}" r="9" stroke="#191243" stroke-width="3" fill="none"/>')
        svg.append('</g>')
    svg.append('<rect x="1070" width="420" height="1160" fill="#143439"/>')
    for j,line in enumerate(["04    /    GIS REVIEW","Girona × Consell de Cent","Open-world pilot area",
        "","HEIGHT EVIDENCE","Medium confidence","Low confidence","Height unavailable",
        "","OTHER LAYERS","Street and pedestrian links","Mapped trees","Crossings and barriers",
        "Image checks P01–P10","Dashed block boundaries","","SOURCE DATES","LiDAR    2021–23",
        "Local image    2024","Territorial image    2025","OSM    26 December 2026","","EPSG:25831   /   metres",
        "For review only. Access and","signal rules remain unverified."]):
        colour = {5:"#357a77",6:"#80ada6",7:"#d4cdc1",10:"#7a7973",11:"#719336",12:"#60616d",13:"#d85121"}.get(j)
        y=74+j*41
        if colour:
            svg.append(f'<rect x="1106" y="{y-15}" width="17" height="17" fill="{colour}"/>')
        text(1136 if colour else 1105,y,line,23 if j==0 else 18,"#fffaf1")
    svg.append('<path d="M80 1080h230" stroke="#163641" stroke-width="4"/><path d="M981 1090l8-29 8 29-8-6z"/>')
    text(80,1070,"0"); text(250,1070,"200 m"); text(1004,1086,"N")
    text(65,1132,"© OpenStreetMap contributors • ODbL 1.0   /   ICGC • CC BY 4.0   /   URBANX derived heights and annotations",15)
    return "\n".join(svg+["</g></svg>"])
