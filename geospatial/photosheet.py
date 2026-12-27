"""Render independent check-point thumbnails, preserving native pixel addresses."""
from base64 import b64encode
import json
from pathlib import Path
import sys
from geospatial.integrity import ROOT, digest, verify


def sheet(jpeg, metadata):
    verify()
    info = json.loads((ROOT / "inputs/orthophoto.json").read_text(encoding="utf8"))
    if digest(jpeg) != info["image_sha256"] or digest(metadata) != info["info_sha256"]:
        raise ValueError("ICGC inputs do not match the reviewed flight")
    encoded = b64encode(jpeg.read_bytes()).decode()
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1200" height="1000">',
             '<rect width="1200" height="1000" fill="#f6f4ef"/>',
             f'<defs><clipPath id="crop"><rect width="150" height="150"/></clipPath><image id="photo" width="2560" height="2560" xlink:href="data:image/jpeg;base64,{encoded}"/></defs>',
             '<g fill="#17363b" font-family="DejaVu Sans">',
             '<text x="30" y="42" font-size="24" font-weight="bold">URBANX    /    Eixample    •    Independent image checks</text>',
             '<text x="30" y="74" font-size="16">2025 territorial imagery    /    25 cm pixels    /    32 m crops    /    EPSG:25831    /    Accuracy unverified</text>']
    for i, p in enumerate(info["points"]):
        x, y = p["pixel"]
        e, n = p["EN_m"]
        lines += [f'<g transform="translate({30+575*(i//5)} {110+165*(i%5)})">',
                  f'<g clip-path="url(#crop)"><use xlink:href="#photo" transform="scale(1.171875) translate({63.5-x} {63.5-y})"/></g>',
                  '<circle cx="75" cy="75" r="10" stroke="#00ffed" fill="none" stroke-width="2"/>',
                  '<circle cx="75" cy="75" r="1.5" fill="red"/>',
                  f'<text x="168" y="35" font-size="19" font-weight="bold">{p["id"]}    /    pixel {x}, {y}</text>',
                  f'<text x="168" y="64" font-size="14">E {e:.3f}    N {n:.3f} m</text>']
        import textwrap
        for j, part in enumerate(textwrap.wrap(p["target"], 44)):
            lines.append(f'<text x="168" y="{96+j*20}" font-size="15">{part}</text>')
        lines.append('</g>')
    lines += [f'<text x="30" y="974" font-size="15">{info["credit"]}</text>', '</g></svg>']
    return "\n".join(lines)


if __name__ == "__main__":
    Path(sys.argv[3]).write_text(sheet(Path(sys.argv[1]), Path(sys.argv[2])), encoding="utf8")
