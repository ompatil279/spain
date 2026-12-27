import unittest
from shapely.geometry import box
import numpy as np
from geospatial.elevation import estimate, Cloud


class Elevation(unittest.TestCase):
    def test_outlier_and_canopy(self):
        points = [[-1,1,10,8]]*10+[[1,1,22,6]]*25+[[1,1,92,6]]+[[1,1,51,5]]*30
        cloud = Cloud(np.array(points,dtype=float))
        result = cloud.building(box(0,0,3,3))
        self.assertEqual(result["roof_m"],22)
        self.assertEqual(result["ground_m"],10)
        self.assertEqual(result["roof_rejected"],1)
        self.assertEqual(result["vegetation_excluded"],30)
        self.assertEqual(result["confidence"],"low")
        self.assertEqual(cloud.terrain()[0,2],10)

    def test_invalid(self):
        self.assertIsNone(estimate([10]*6,[9]*8)["roof_m"])
        self.assertEqual(estimate([],[])["confidence"],"unavailable")
