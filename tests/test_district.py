import json
from pathlib import Path
import tempfile
import unittest
from pyproj import Transformer
from districts.package import Package, trace

ROOT = Path(__file__).resolve().parents[1]/"districts"


class DistrictTest(unittest.TestCase):
    def setUp(self):
        self.city = Package.read(ROOT/"madrid.fixture.json")

    def test_madrid_return_and_optional_sinks(self):
        city = self.city
        projected = Transformer.from_crs(4326, city.crs, always_xy=True)
        dest = city.local(projected.transform(-3.7033,40.4167))
        self.assertEqual(city.owner(dest), city.target)
        points = [(1,-1), dest, (1,-1)]
        offline = trace(city,points)
        self.assertEqual(offline[0], [(0,-1), (1,-1), (0,-1)])
        events, health = [], []
        self.assertEqual(offline, trace(city,points,events.append,health.append))
        self.assertEqual(events[1], ("district.entered","madrid.synthetic",(1,-1),2))
        self.assertEqual(health[-1], ("stream.transition","madrid.synthetic",3))
        def fail(event):
            raise ConnectionError()
        degraded = trace(city,points,fail,lambda event: "pause")
        self.assertEqual(degraded[:2], offline[:2])
        self.assertEqual(len(degraded[2]),3)

    def test_corner_and_exact_negative_edge(self):
        city = self.city
        self.assertEqual(city.owner((-32,0)), (-1,0))
        self.assertEqual(trace(city,[(-64,-64),(64,64)])[0],
                         [(-2,-2),(-1,-1),(0,0),(1,1)])
        self.assertEqual(trace(city,[(-32,10),(-32,-10)])[0], [(-1,0),(-1,-1)])

    def test_reject_unsafe_overrides(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)/"input.json"
            for key,value in (("crs","EPSG:4326"),("crs","EPSG:25831"),("runtime",True),
                              ("assets",{}),("demand",{"mode":"live"}),("layers",["other"])):
                data = json.loads((ROOT/"madrid.fixture.json").read_bytes())
                data[key] = value
                path.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    Package.read(path)
