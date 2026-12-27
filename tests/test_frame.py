from datetime import datetime, timedelta
import math
import unittest
from simulation import frame as f


class Coordinates(unittest.TestCase):
    def test_axes_and_turn(self):
        for i, (e,n) in enumerate([(0,1),(1,0),(0,-1),(-1,0)]):
            self.assertEqual(f.heading(e,n),90*i)
            self.assertEqual(f.ue(e,n,1),(100*n,100*e,100))
        self.assertEqual(f.turn(45,315),-90)
        self.assertEqual(f.turn(359,1),2)
        with self.assertRaises(ValueError):
            f.heading(0,0)

    def test_precision_and_offsets(self):
        self.assertLess(math.dist(f.local(*f.FRAME["origin_lonlat"],0),(0,0,0)),0.01)
        for p in [(0,0,0),(-456.123,390.21,35.9),(0.01,-0.01,-1)]:
            self.assertLess(math.dist(f.from_ue(*f.ue(*p)),p),0.01)
            self.assertLess(math.dist(f.local(*f.geographic(*p)),p),0.01)
            args = ((-430000,-4582000),"EPSG:25831")
            self.assertLess(math.dist(f.from_sumo(*f.sumo_xy(*p[:2],*args),*args),p[:2]),0.01)
        self.assertAlmostEqual(f.sumo_xy(0,0,*args)[0],689.754408,5)
        with self.assertRaises(ValueError):
            f.from_sumo(0,0,(0,0),"EPSG:4326")

    def test_madrid(self):
        with self.assertRaisesRegex(ValueError,"nonexistent"):
            f.madrid_utc(datetime(2026,3,29,2,30))
        t = datetime(2026,10,25,2,30)
        with self.assertRaisesRegex(ValueError,"ambiguous"):
            f.madrid_utc(t)
        self.assertEqual(f.madrid_utc(t,1)-f.madrid_utc(t,0),timedelta(hours=1))
        self.assertEqual(f.instant("2026-03-29T00:59:59Z",20,50000).astimezone(f.MADRID).hour,3)
        with self.assertRaises(ValueError):
            f.instant("2026-03-29T00:59:59Z",0.1,50000)
