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

    def test_footways_must_share_nodes(self):
        from districts.corridor import route
        city = self.city
        nodes = {k:{"en":city.origin} for k in ("fixture.a","fixture.b","x","y")}
        nodes["first"] = {"tags":{"highway":"footway"},"refs":["fixture.a","x"]}
        nodes["second"] = {"tags":{"highway":"footway"},"refs":["y","fixture.b"]}
        with self.assertRaises(ValueError):
            route(city,nodes)
        nodes["second"]["refs"][0] = "x"
        self.assertEqual(len(route(city,nodes)),3)
        nodes["second"]["tags"]["access"] = "private"
        with self.assertRaises(ValueError):
            route(city,nodes)

    def test_disk_handoff(self):
        from districts.verify import verify
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            cells = [(-5,-5),(-6,-5),(-7,-5),(-8,-5)]
            visits = cells + cells[-2::-1]
            (folder/"review.json").write_text(json.dumps({"cells":cells}))
            for i,j in cells:
                (folder/f"{i}_{j}.json").write_text('{"links":[1],"buildings":[],"trees":[]}')
            self.assertEqual(verify(folder,visits)["reloads"],2)
            with self.assertRaisesRegex(ValueError,"diverged"):
                verify(folder,visits[:-1])
            (folder/"-7_-5.json").write_text('{}')
            with self.assertRaisesRegex(ValueError,"incomplete"):
                verify(folder,visits)

    def test_cost_requires_complete_accepted_sample(self):
        from districts.estimate import estimate, TASKS
        rows = [dict(cell="fixture", task=t, hours="1.25", eur_per_hour="10", accepted="yes")
                for t in TASKS]
        self.assertEqual(estimate(rows,9)["labour_eur"],450)
        for bad in ([], rows[1:], rows+rows, [dict(r,hours="NaN") for r in rows],
                    [dict(r,accepted="no") for r in rows]):
            with self.assertRaises(ValueError):
                estimate(bad,9)
