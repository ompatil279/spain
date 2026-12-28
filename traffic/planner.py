"""Build a self-contained offline editor, with checked route geometry and run evidence."""
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

from traffic.planning import EFFECTS, Scenario, inspect


def build(folder, evidence, output):
    report = json.loads(evidence.read_bytes())
    scenarios = report["scenarios"]
    shapes, _ = inspect(folder, Scenario(scenarios[0]["key"]))
    if json.loads(json.dumps(shapes)) != report["shapes"]:
        raise ValueError("geometry mismatch")
    roads = []
    for edge in ET.parse(folder/"eix.net.xml").findall("edge"):
        if edge.get("function") or not edge.get("type", "").startswith("highway"):
            continue
        points = [list(map(float, p.split(",")[:2])) for p in edge.find("lane").get("shape").split()]
        if any(1760 < x < 2240 and 1140 < y < 1540 for x, y in points):
            roads.append(points)
    template = Path(__file__).with_name("planner.html").read_text(encoding="utf8")
    payload = json.dumps([report, EFFECTS, roads], allow_nan=False).replace("<", "\\u003c")
    output.write_text(template.replace("/*DATA*/", payload), encoding="utf8")


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
