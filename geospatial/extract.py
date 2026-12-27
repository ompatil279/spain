"""Minimize an authorized OSM 0.6 XML pilot export to public street attributes."""
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

FIELDS = set("name highway access vehicle motor_vehicle motorcar bicycle foot oneway oneway:bicycle "
             "maxspeed surface sidewalk footway crossing crossing:signals kerb bridge tunnel layer "
             "barrier wheelchair lit width lanes".split())


def extract(path):
    root = ET.parse(path).getroot()
    if root.tag != "osm" or root.get("version") != "0.6":
        raise ValueError("Expected OSM 0.6")
    nodes, ways = {}, {}

    def tags(element):
        return {t.get("k"): t.get("v") for t in element.findall("tag") if t.get("k") in FIELDS}

    for w in root.findall("way"):
        t = tags(w)
        if t.get("highway") in {"primary", "secondary", "tertiary", "residential", "unclassified",
                                "pedestrian", "footway", "living_street", "path", "cycleway"}:
            ways[w.get("id")] = [t, [p.get("ref") for p in w.findall("nd")], w.get("timestamp")]
    used = {n for _, refs, _ in ways.values() for n in refs}
    for n in root.findall("node"):
        if n.get("id") in used:
            nodes[n.get("id")] = [[float(n.get("lon")), float(n.get("lat"))], tags(n)]
    if used != nodes.keys() or not ways:
        raise ValueError("Incomplete street data")
    return json.dumps(dict(credit="© OpenStreetMap contributors, ODbL 1.0, https://www.openstreetmap.org/copyright",
                           nodes=nodes, ways=ways), sort_keys=True, ensure_ascii=False, separators=(",", ":"))+"\n"


if __name__ == "__main__":
    Path(sys.argv[2]).write_text(extract(sys.argv[1]), encoding="utf8", newline="\n")
