import json
import math
import unittest
from xml.etree import ElementTree

from geospatial.integrity import ROOT, digest
from geospatial.network import graph, shortest
from geospatial.plan import build


def read(name):
    return json.loads((ROOT / "inputs" / name).read_text(encoding="utf8"))


class Survey(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.outputs = build()
        cls.features = {f["id"]: f for f in json.loads(cls.outputs["pilot.geojson"])["features"]}
        cls.data = read("streets.json")

    def test_regeneration(self):
        ElementTree.fromstring(self.outputs["pilot.svg"])
        for name, expected in self.outputs.items():
            self.assertEqual((ROOT / name).read_text(encoding="utf8"), expected)

    def test_block_topology(self):
        boundary = self.features["routing"]["geometry"]["coordinates"][0]
        (left, bottom), (right, top) = boundary[0], boundary[2]
        edges = set()
        for i in range(1, 10):
            ring = self.features[f"B{i}"]["geometry"]["coordinates"][0]
            self.assertEqual(ring[0], ring[-1])
            for a, b in zip(ring, ring[1:]):
                self.assertTrue(left < a[0] < right and bottom < a[1] < top)
                self.assertNotIn((tuple(a), tuple(b)), edges)
                edges.add((tuple(a), tuple(b)))
        self.assertEqual(sum((b,a) in edges for a,b in edges), 24)

    def test_walk_and_disputes(self):
        route = self.features["walk"]
        path = route["geometry"]["coordinates"]
        self.assertIn(self.features["junction"]["geometry"]["coordinates"], path)
        self.assertFalse(self.features["junction"]["properties"]["through_traffic"])
        ids = route["properties"]["way_ids"]
        self.assertEqual(len(ids), len(path)-1)
        self.assertTrue({"1192962000","1185524854"}.issubset(ids))
        length = 0
        for a,b,k in zip(path,path[1:],ids):
            t, refs, _ = self.data["ways"][k]
            self.assertIn(t["highway"], {"footway","living_street","pedestrian"})
            line = [self.data["nodes"][n][0] for n in refs]
            for p in (a,b):
                if p not in (path[0],path[-1]):
                    self.assertIn(p, line)
            length += math.hypot((a[0]-b[0])*83630,(a[1]-b[1])*111060)
        self.assertAlmostEqual(length, 300, delta=0.2)

    def test_no_proximity_or_private_shortcut(self):
        data = {"nodes": {k: [[0,0],{}] for k in "abc"},
                "ways": {"1":[{"highway":"footway"},["a","b"],None],
                         "2":[{"highway":"footway","access":"private"},["b","c"],None]}}
        with self.assertRaises(ValueError):
            shortest(graph(data, lambda n: (0,0)), "a","c")

    def test_imagery_holdouts(self):
        image = read("orthophoto.json")
        self.assertEqual(len({tuple(p["pixel"]) for p in image["points"]}), 10)
        for point in image["points"]:
            i,j = point["pixel"]
            self.assertTrue(0 <= i < 2560 and 0 <= j < 2560)
            self.assertEqual(point["EN_m"], [430274+(i+.5)*.25,4583259-(j+.5)*.25])
        self.assertIsNone(image["accuracy_m"])

    def test_references(self):
        cameras = read("review.json")["cameras"]
        self.assertEqual(len({p["url"] for p in cameras}),6)
        self.assertTrue(all(p["author"] and p["licence"] and not p["pose_verified"] for p in cameras))
        self.assertEqual(read("sources.json")[4]["subset_sha256"], digest(ROOT / "inputs/streets.json"))
