"""Verify the supplied briefs and the complete local survey input set."""
import argparse
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parent
BRIEFS = ("UrbanX_Barcelona.xlsx", "Pasted markdown.md", "UrbanX_Barcelona_Prompts.md")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def extract(workbook):
    with zipfile.ZipFile(workbook) as z:
        page = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        rels = ET.fromstring(z.read("xl/worksheets/_rels/sheet1.xml.rels"))
    targets = {r.get("Id"): r.get("Target") for r in rels if r.get("Type").endswith("/hyperlink")}
    ns = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    links = {a.get("ref"): targets[a.get(ns + "id")] for a in page.findall(".//{*}hyperlink")}
    rows = []
    for n in range(4, 18):
        def cell(col):
            return page.find(f".//{{*}}c[@r='{col}{n}']/{{*}}is/{{*}}t").text
        rows.append(dict(cell=f"E{n}", url=links[f"E{n}"], provider=cell("B"),
                         layer=cell("A"), use=cell("C"), caution=cell("D")))
    if len(links) != len(rows) or len(set(links.values())) != len(rows):
        raise ValueError("Unexpected source catalogue")
    return rows


def verify(root=ROOT, briefs=None):
    lock = json.loads((root / "manifest.json").read_text(encoding="utf8"))
    files = {}
    for folder in ("inputs", "raw"):
        for path in (root / folder).rglob("*"):
            if path.is_symlink():
                raise ValueError(f"Unexpected symlink {path}")
            if path.is_file():
                files[path.relative_to(root).as_posix()] = digest(path)
    if files != lock["sha256"]:
        raise ValueError("Changed or missing inputs: " + str(sorted(
            k for k in files.keys() | lock["sha256"].keys() if files.get(k) != lock["sha256"].get(k))))
    if briefs:
        if {n: digest(briefs / n) for n in BRIEFS} != lock["briefs"]:
            raise ValueError("Brief checksum mismatch")
        catalogue = json.loads((root / "inputs/sources.json").read_text(encoding="utf8"))
        actual = extract(briefs / BRIEFS[0])
        if actual != [r["workbook"] for r in catalogue]:
            raise ValueError("Workbook mismatch")
    return len(files)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--briefs", type=Path)
    parser.add_argument("--osm", type=Path)
    opts = parser.parse_args()
    if opts.osm:
        from geospatial.extract import extract as streets
        osm = json.loads((ROOT / "inputs/sources.json").read_text(encoding="utf8"))[4]
        if digest(opts.osm) != osm["checksum"]:
            raise ValueError("OSM snapshot mismatch")
        if streets(opts.osm).encode() != (ROOT / osm["local_subset"]).read_bytes():
            raise ValueError("Street subset mismatch")
        print("OSM XML and regenerated subset verified")
    print("Verified survey inputs:", verify(briefs=opts.briefs))
    print("Private briefs and workbook hyperlinks:", "verified" if opts.briefs else "not supplied")
