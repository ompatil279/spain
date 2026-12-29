"""Synthetic negative controls only. These rows are never published as pilot frames."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from benchmarks.budget import template, capture, compare, audit, TRACKS, METRICS, CHANGES


class Budget(unittest.TestCase):
    def test_matrix(self):
        data = template()
        self.assertEqual(len(data["runs"]), 25)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"manifest.json").write_text(json.dumps(data))
            self.assertRaisesRegex(ValueError, "hardware", audit, root)

    def test_wet(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            key = "q2-wet"
            path = folder/(key+".csv")
            header = ("elapsed_s,frame_ms,tick,e_m,n_m,eye_z_m,yaw,pitch,fov,ram_bytes,width,"
                      "height,rate,frozen,view,weather,seed,preset,night,crowd,band0,band1,"
                      "band2,band3,band4,rain_fraction\n")
            times = [20]*4500
            times[0], times[1] = 10, 30
            total = 0
            rows = []
            for dt in times:
                total += dt
                t = total/1000
                rows.append(f"{t},{dt},{total//50},{t},0,1.6,0,0,90,512,2560,1440,"
                            "1,0,0,4,279,2,1,5,5,0,0,0,0,1\n")
            path.write_text(header+"".join(rows))
            (folder/(key+".utrace")).write_bytes(b"synthetic control")
            trips = folder/(key+".trips.json")
            trips.write_text('[{"id":"car","status":"arrived","last_tick":120}]')
            info = dict(warmup_s=30, peak_vram_bytes=123, pop_in=0, close_detail=True,
                        review="test", insights_ms=dict.fromkeys(TRACKS, 1))
            args = folder, key, info, (2560,1440)
            r = capture(*args)
            self.assertEqual([r[x] for x in METRICS[:3]], [20]*3)
            self.assertEqual(r["crowd_s"], 90)
            self.assertLess(r["max_drift_s"], .05)
            self.assertRaisesRegex(ValueError, "resolution", capture, folder,key,info,(1920,1080))
            for source, replacement, error in [
                ("279,2,1", "279,3,1", "preset"), ("1,5,5,0", "1,0,5,0", "crowd"),
                ("0,0,0,0,1\n", "0,0,0,0,0\n", "storm")]:
                path.write_text(header+"".join(rows).replace(source, replacement))
                self.assertRaisesRegex(ValueError, error, capture, *args)
            path.write_text(header+"".join(rows))
            trips.write_text("[]")
            self.assertRaisesRegex(ValueError, "outcomes", capture, *args)

    def test_isolation(self):
        row = dict.fromkeys(METRICS, 1)
        row.update(trace="a", digest="b", position_samples=[[0,0]], close_detail=True,
                   insights_ms=dict.fromkeys(TRACKS, 1), outcomes=["trip"])
        a = dict(hardware="fixture", resolution=[1920,1080], settings=dict.fromkeys(CHANGES,"A"),
                 runs={"walk":row}, change="baseline")
        b = deepcopy(a)
        b["change"] = "pooling"
        b["settings"]["pooling"] = "B"
        self.assertRaisesRegex(ValueError, "reused", compare, a, b)
        b["runs"]["walk"].update(trace="c", digest="d", p95_ms=2)
        self.assertEqual(compare(a,b)["walk"]["p95_ms"],1)
        for field, value in (("close_detail",False), ("outcomes",[]), ("position_samples",[[5,2]])):
            bad = deepcopy(b)
            bad["runs"]["walk"][field] = value
            self.assertRaises(ValueError, compare, a, bad)
        b["settings"]["lumen"] = "C"
        self.assertRaisesRegex(ValueError, "exactly one", compare, a, b)
