"""Confirm the pilot signal, pedestrian path and two through links before a trial."""
import json
from xml.etree import ElementTree as ET

from pyproj import Geod
from geospatial.integrity import digest, ROOT


def verify(source, folder):
    data = json.loads((folder/"network.json").read_bytes())
    net = folder/"eix.net.xml"
    expected = json.loads((ROOT/"inputs/sources.json").read_bytes())[4]["checksum"]
    if digest(source) != expected or data["source"] != expected or digest(net) != data["network"]:
        raise ValueError("network or source mismatch")
    osm = ET.parse(source)
    def tags(kind, key):
        obj = osm.find(f"{kind}[@id='{key}']")
        return {x.get("k"): x.get("v") for x in obj.findall("tag")}
    if (tags("node", 3184416461)["crossing"] != "traffic_signals"
            or tags("node", 10021413757)["highway"] != "traffic_signals"
            or tags("way", 1408524842)["highway"] != "primary"
            or tags("way", 611728239)["footway"] != "crossing"):
        raise ValueError("signal or crossing changed")
    path = [n.get("ref") for n in osm.findall("way[@id='611728239']/nd")]
    points = [osm.find(f"node[@id='{key}']") for key in path]
    metres = Geod(ellps="WGS84").line_length([float(n.get("lon")) for n in points],
                                             [float(n.get("lat")) for n in points])
    if "3184416461" not in path or metres > 25:
        raise ValueError("crossing exceeds synthetic clearance at 1 m/s")
    key = data["signals"]["arago"]["id"]
    tree = ET.parse(net)
    pairs = {(c.get("from"), c.get("to")) for c in tree.findall("connection")
             if c.get("tl") == key and c.get("dir") == "s"}
    if "3184416461" not in key or not {("1408524841#1", "1408524842#2"),
                                      ("1025549398#7", "1025549398#9")} <= pairs:
        raise ValueError("missing through links")
    return dict(source=expected, network=data["network"], signal=key,
                crossing=611728239, metres=round(metres, 2))
