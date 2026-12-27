"""Review plan drawn from the actual UFS payload. No Unreal dependency."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from simulation.UrbanX.Tools.layout import layout
from simulation.frame import FRAME

ROOT = Path(__file__).resolve().parent


def render():
    canvas = Image.new("RGB", (1180, 720), "#101c29")
    d = ImageDraw.Draw(canvas)
    white, teal, orange, grey = "#f4f6f9", "#5dd4c3", "#ffaf51", "#aec1cf"

    def label(x, y, s, size=19, color=white):
        d.text((x, y), s, font=ImageFont.load_default(size=size), fill=color)

    payload = (ROOT / "UrbanX/Content/UrbanXData/Eixample.uxcity").read_text().splitlines()
    for xy in range(40, 720, 160):
        d.line((xy, 0, xy, 720), "#293949")
        d.line((0, xy, 720, xy), "#293949")
    for line in payload[1:]:
        a, b, c, f = map(int, line.split()[-4:])
        road = line.startswith("R")
        d.line((360+a/40, 360-b/40, 360+c/40, 360-f/40),
               orange if road else "#688b9f", 3 if road else 2)
    d.rectangle((720, 0, 1180, 720), "#192b3c")
    label(752, 36, "URBANX    /    BARCELONA    05", 18, teal)
    label(752, 82, "Eixample", 44)
    label(752, 148, "Girona x Consell de Cent", 25)
    label(752, 194, "Offline GIS plan   /   288 m across", 19, grey)
    for i, (color, title) in enumerate([(orange, "Street and path links"), ("#688b9f", "Building outlines"),
                                         (white, "Origin   /   OSM 11142084213"), (teal, "Player start   /   facing 35 degrees")]):
        y = 263 + i*40
        d.line((752, y, 780, y), color, 5)
        label(795, y-11, title)
    label(752, 452, "ORIGIN    /    EPSG:25831", 16, grey)
    e, n = FRAME["origin_en_m"]
    label(752, 486, f"E {e:.3f}    N {n:.3f}", 21)
    label(752, 529, "UE   X north   /   Y east   /   Z test plane", 18, grey)
    label(752, 635, "Data (c) OpenStreetMap contributors", 17, grey)
    label(752, 663, "openstreetmap.org/copyright", 17, grey)
    d.ellipse((353, 353, 367, 367), "#101c29", white, 3)
    x, y, _ = next(item.xyz for item in layout() if item.kind == "PlayerStart")
    u, v = 360+y/40, 360-x/40
    d.ellipse((u-4, v-4, u+4, v+4), teal)
    d.rectangle((16, 16, 72, 108), "#101c29")
    label(35, 24, "N")
    d.polygon([(43, 51), (33, 92), (43, 84), (53, 92)], white)
    d.rectangle((14, 652, 148, 708), "#101c29")
    label(56, 659, "40 m", 17)
    d.line((30, 690, 130, 690), white, 4)
    return canvas


if __name__ == "__main__":
    render().save(ROOT.parent / "docs/evidence/pilot05.png")
